import type { CompilerVisualTrace, VisualLanguage } from "./compilerVisualization";

export const VISUAL_CACHE_SCHEMA = "bountyforge-visual-cache-v1";
const STORE = "visual-artifacts-v1";
const MEMORY_CACHE_LIMIT = 32;
const INDEXED_DB_CACHE_LIMIT = 64;
const memoryCache = new Map<string, CompilerVisualTrace>();
type CacheEnvelope = { trace: CompilerVisualTrace; touchedAt: number };

function cacheKey(scope: string, language: VisualLanguage, codeHash: string) {
  const boundedScope = encodeURIComponent(String(scope || "guest").trim().slice(0, 120));
  return `${VISUAL_CACHE_SCHEMA}:${boundedScope}:${language}:${codeHash}`;
}

function database(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === "undefined") return Promise.resolve(null);
  return new Promise((resolve) => {
    const request = indexedDB.open("bountycode-visual-cache", 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE)) db.createObjectStore(STORE);
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => resolve(null);
  });
}

function remember(key: string, trace: CompilerVisualTrace) {
  memoryCache.delete(key);
  memoryCache.set(key, trace);
  while (memoryCache.size > MEMORY_CACHE_LIMIT) memoryCache.delete(memoryCache.keys().next().value as string);
}

async function trimIndexedDb(db: IDBDatabase): Promise<void> {
  const records = await new Promise<Array<{ key: IDBValidKey; touchedAt: number }>>((resolve) => {
    const transaction = db.transaction(STORE, "readonly");
    const cursorRequest = transaction.objectStore(STORE).openCursor();
    const found: Array<{ key: IDBValidKey; touchedAt: number }> = [];
    cursorRequest.onsuccess = () => {
      const cursor = cursorRequest.result;
      if (!cursor) return;
      const value = cursor.value as Partial<CacheEnvelope>;
      found.push({ key: cursor.key, touchedAt: typeof value?.touchedAt === "number" ? value.touchedAt : 0 });
      cursor.continue();
    };
    transaction.oncomplete = () => resolve(found);
    transaction.onerror = () => resolve(found);
    transaction.onabort = () => resolve(found);
  });
  const stale = records.sort((left, right) => left.touchedAt - right.touchedAt).slice(0, Math.max(0, records.length - INDEXED_DB_CACHE_LIMIT));
  if (!stale.length) return;
  await new Promise<void>((resolve) => {
    const transaction = db.transaction(STORE, "readwrite");
    const store = transaction.objectStore(STORE);
    stale.forEach((record) => store.delete(record.key));
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => resolve();
    transaction.onabort = () => resolve();
  });
}

function isCacheEnvelope(value: unknown): value is CacheEnvelope {
  return Boolean(value && typeof value === "object" && "trace" in value && "touchedAt" in value);
}

function touchIndexedDb(db: IDBDatabase, key: string, trace: CompilerVisualTrace) {
  try {
    const transaction = db.transaction(STORE, "readwrite");
    transaction.objectStore(STORE).put({ trace, touchedAt: Date.now() } satisfies CacheEnvelope, key);
  } catch {
    // Cache freshness is best effort; the visual trace is already usable.
  }
}

async function writeIndexedDb(db: IDBDatabase, key: string, trace: CompilerVisualTrace): Promise<void> {
  await new Promise<void>((resolve) => {
    const transaction = db.transaction(STORE, "readwrite");
    const request = transaction.objectStore(STORE).put({ trace, touchedAt: Date.now() } satisfies CacheEnvelope, key);
    request.onsuccess = () => resolve();
    request.onerror = () => resolve();
  });
}

/*
 * Keep the envelope private. Consumers only ever receive a validated trace,
 * and old raw trace values remain readable after the cache policy upgrade.
 */
function unpackCacheValue(value: unknown): CompilerVisualTrace | null {
  if (isCacheEnvelope(value)) return value.trace;
  return value && typeof value === "object" ? value as CompilerVisualTrace : null;
}

export async function getCachedVisualTrace(scope: string, language: VisualLanguage, codeHash: string): Promise<CompilerVisualTrace | null> {
  const key = cacheKey(scope, language, codeHash);
  const inMemory = memoryCache.get(key);
  if (inMemory) {
    remember(key, inMemory);
    return inMemory;
  }
  const db = await database();
  if (!db) return null;
  return new Promise((resolve) => {
    const request = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
    request.onsuccess = () => {
      const trace = unpackCacheValue(request.result);
      if (trace) {
        remember(key, trace);
        touchIndexedDb(db, key, trace);
      }
      resolve(trace ?? null);
    };
    request.onerror = () => resolve(null);
  });
}

export async function putCachedVisualTrace(scope: string, trace: CompilerVisualTrace): Promise<void> {
  const key = cacheKey(scope, trace.language, trace.codeHash);
  remember(key, trace);
  const db = await database();
  if (!db) return;
  await writeIndexedDb(db, key, trace);
  await trimIndexedDb(db);
}

export function clearVisualMemoryCache() {
  memoryCache.clear();
}
