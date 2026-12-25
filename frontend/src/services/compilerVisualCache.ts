import type { CompilerVisualTrace, VisualLanguage } from "./compilerVisualization";

export const VISUAL_CACHE_SCHEMA = "bountyforge-visual-cache-v1";
const STORE = "visual-artifacts";
const memoryCache = new Map<string, CompilerVisualTrace>();

function cacheKey(scope: string, language: VisualLanguage, codeHash: string) {
  return `${VISUAL_CACHE_SCHEMA}:${scope}:${language}:${codeHash}`;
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

export async function getCachedVisualTrace(scope: string, language: VisualLanguage, codeHash: string): Promise<CompilerVisualTrace | null> {
  const key = cacheKey(scope, language, codeHash);
  const inMemory = memoryCache.get(key);
  if (inMemory) return inMemory;
  const db = await database();
  if (!db) return null;
  return new Promise((resolve) => {
    const request = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
    request.onsuccess = () => resolve(request.result ?? null);
    request.onerror = () => resolve(null);
  });
}

export async function putCachedVisualTrace(scope: string, trace: CompilerVisualTrace): Promise<void> {
  const key = cacheKey(scope, trace.language, trace.codeHash);
  memoryCache.set(key, trace);
  const db = await database();
  if (!db) return;
  await new Promise<void>((resolve) => {
    const request = db.transaction(STORE, "readwrite").objectStore(STORE).put(trace, key);
    request.onsuccess = () => resolve();
    request.onerror = () => resolve();
  });
}

export function clearVisualMemoryCache() {
  memoryCache.clear();
}
