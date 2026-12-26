import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { RefreshCw, Plus, Trash2, Search } from "lucide-react";

import HashRouteAnimation, { type HashRoute } from "./HashRouteAnimation";

export interface HashTableLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_ENTRIES: Record<string, string> = {
  "alice": "555-1234",
  "bob": "555-5678",
  "carol": "555-9012",
};

const hashCode = (key: string, buckets: number) => {
  let hash = 0;
  for (let i = 0; i < key.length; i++) {
    hash = (hash * 31 + key.charCodeAt(i)) % buckets;
  }
  return hash;
};

const HashTableLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: HashTableLabProps) => {
  const BUCKETS = 10;
  const [entries, setEntries] = useState<Record<string, string>>(
    parameters?.entries ? { ...(parameters.entries as Record<string, string>) } : { ...DEFAULT_ENTRIES }
  );
  const [mode, setMode] = useState<"basic" | "deep" | "revision">("basic");
  const [route, setRoute] = useState<HashRoute | null>(null);
  const [key, setKey] = useState("");
  const [value, setValue] = useState("");
  const [lookupKey, setLookupKey] = useState("");
  const [lookupResult, setLookupResult] = useState<{ found: boolean; value?: string; bucket?: number } | null>(null);
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const buckets = useMemo(() => {
    const b: Array<{ index: number; entries: Array<[string, string]> }> = [];
    for (let i = 0; i < BUCKETS; i++) {
      b.push({ index: i, entries: [] });
    }
    Object.entries(entries).forEach(([k, v]) => {
      const bucket = hashCode(k, BUCKETS);
      b[bucket].entries.push([k, v]);
    });
    return b;
  }, [entries]);

  const handlePut = useCallback(() => {
    if (!key.trim()) {
      setError("Enter a key");
      return;
    }
    setError(null);
    const next = { ...entries, [key]: value || "" };
    setEntries(next);
    setLookupResult(null);
    setRoute({ key, bucket: hashCode(key, BUCKETS), operation: "put", comparisons: [], result: Object.prototype.hasOwnProperty.call(entries, key) ? "The same key already exists, so its value is updated." : "A new key-value pair is stored in the selected bucket." });
    setOutput([`Put "${key}" → "${value}" at bucket ${hashCode(key, BUCKETS)}`]);
    setKey("");
    setValue("");
    onAction?.("put", { key, value, entries: next });
  }, [entries, key, value, onAction]);

  const handleGet = useCallback(() => {
    if (!lookupKey.trim()) {
      setError("Enter a key to look up");
      return;
    }
    setError(null);
    const bucket = hashCode(lookupKey, BUCKETS);
    const comparisons: string[] = [];
    const match = buckets[bucket].entries.find(([storedKey]) => { comparisons.push(storedKey); return storedKey === lookupKey; });
    const found = match !== undefined;
    setRoute({ key: lookupKey, bucket, operation: "get", comparisons, result: found ? `Matching key found. Return its value: ${match?.[1]}.` : "No matching key in this bucket; the requested key is absent." });
    setLookupResult({ found, value: found ? entries[lookupKey] : undefined, bucket });
    setOutput([found ? `Found "${lookupKey}" → "${entries[lookupKey]}" (bucket ${bucket})` : `"${lookupKey}" not found`]);
    setLookupKey("");
    onAction?.("get", { key: lookupKey, found, bucket });
  }, [entries, buckets, lookupKey, onAction]);

  const handleDelete = useCallback(() => {
    if (!key.trim() || !Object.prototype.hasOwnProperty.call(entries, key)) {
      setError("Key not found");
      return;
    }
    setError(null);
    const next = { ...entries };
    delete next[key];
    setEntries(next);
    setLookupResult(null);
    setRoute({ key, bucket: hashCode(key, BUCKETS), operation: "delete", comparisons: [], result: "The matching key and its value are removed. Other keys in this bucket remain." });
    setOutput([`Deleted "${key}"`]);
    setKey("");
    onAction?.("delete", { key, entries: next });
  }, [entries, key, onAction]);

  const reset = useCallback(() => {
    setEntries({ ...DEFAULT_ENTRIES });
    setKey("");
    setValue("");
    setLookupKey("");
    setLookupResult(null);
    setRoute(null);
    setOutput([]);
    setError(null);
    onAction?.("reset", { entries: DEFAULT_ENTRIES });
  }, [onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Hash Table Laboratory</h3>
            <p className="text-xs text-text-muted">
              Key-value storage with hashing — collisions use chaining
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(1) avg · O(n) worst
          </span>
        </div>
      </div>

      <div className="p-3 sm:p-6">
        <div className="mb-4 space-y-3">
          <div role="group" aria-label="Explanation depth" className="flex flex-wrap gap-2">{(["basic","deep","revision"] as const).map(m => <button key={m} type="button" aria-pressed={mode===m} onClick={()=>setMode(m)} className={`min-h-11 rounded-lg border px-3 text-sm font-medium ${mode===m?"border-emerald-700 bg-emerald-50 text-emerald-900":"border-slate-200 text-slate-700"}`}>{m==="basic"?"Learn from zero":m==="deep"?"Deep dive":"Quick revision"}</button>)}</div>
          <div className="rounded-lg border-l-4 border-emerald-700 bg-slate-50 p-4 text-slate-900"><p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Remember for interviews</p><p className="mt-1 text-base font-semibold leading-7">A hash map stores key-value pairs and uses hashing to locate entries efficiently.</p></div>
          {mode==="basic" && <div className="space-y-2 text-base leading-7 text-slate-800"><p>Imagine a phone directory. Instead of reading every record, give the computer a name (the key) and it can find the phone number (the value). A bucket is a numbered storage location.</p><p>When 12 items are grouped in fives, 2 remain. The remainder operator (%) gives this leftover. Our lab uses a simplified string hash that combines character codes and keeps the remainder modulo 10, so every key has a destination from 0 to 9. Different keys may share that destination; compare the original keys to tell them apart.</p></div>}
          {mode==="deep" && <div className="space-y-2 text-sm leading-7 text-slate-800"><p>Conceptual memory view: a bucket array leads to collections of entries, each with its original key and value. Lookup computes the index, examines the entries in that bucket and tests key equality. Updating a matching key changes the value, not the key identity.</p><p>The toy index recurrence is h = (31 × h + character code) % 10. The real memory layout, hash computation and collision strategy depend on language and implementation. No physical addresses are implied by this visualization.</p><p>With a suitable distribution and bounded load, expected lookup is constant in entry count for bounded-length keys. A long chain can require linear comparisons; computing a string hash also depends on key length.</p></div>}
          {mode==="revision" && <p className="text-base leading-7 text-slate-800">Recall: key → hash/index → bucket → equality check → value. Try inserting two distinct keys that share a bucket, then retrieve each and explain why one does not overwrite the other. This is formative practice, not independent mastery evidence.</p>}
          {route && <HashRouteAnimation key={`${route.operation}:${route.key}:${route.result}`} route={route} bucketCount={BUCKETS}/>}
        </div>
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Buckets
              </label>
              <div className="flex flex-wrap gap-1 mb-3">
                {buckets.map((b) => (
                  <div
                    key={b.index}
                    className={`rounded border p-2 text-[10px] min-w-[60px] ${b.entries.length > 0 ? "border-blue-300 bg-blue-50" : "border-border bg-white/50"}`}
                  >
                    <div className="font-mono font-bold text-text-primary">{`Bucket ${b.index}`}</div>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {b.entries.map(([k, v]) => (
                        <span key={k} className="text-xs break-all text-text-primary bg-white px-1 py-0.5 rounded border border-border">
                          {`${k}:${v}`}
                        </span>
                      ))}
                      {b.entries.length === 0 && <span className="text-[9px] text-text-muted">empty</span>}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
              <div className="flex gap-2">
                <input
                  aria-label="Entry key" placeholder="key"
                  className="min-w-0 basis-28 flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  value={key}
                  onChange={(e) => setKey(e.target.value)}
                />
                <input
                  aria-label="Entry value" placeholder="value"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                />
                <Button variant="primary" size="sm" onClick={handlePut}>
                  <Plus size={12} className="mr-2" /> Put
                </Button>
                <Button variant="outline" size="sm" onClick={handleDelete} disabled={!key.trim()}>
                  <Trash2 size={12} className="mr-2" /> Delete
                </Button>
              </div>
              <div className="flex flex-wrap gap-2 mt-3">
                <input
                  aria-label="Lookup key" placeholder="lookup key"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  value={lookupKey}
                  onChange={(e) => setLookupKey(e.target.value)}
                />
                <Button variant="outline" size="sm" onClick={handleGet} disabled={!lookupKey.trim()}>
                  <Search size={12} className="mr-2" /> Get
                </Button>
              </div>
              {lookupResult && (
                <div className="mt-2 p-2 rounded bg-blue-50 border border-blue-200 text-[10px]">
                  {lookupResult.found
                    ? `Found in bucket ${lookupResult.bucket ?? "?"}: "${lookupResult.value}"`
                    : "Not found"}
                </div>
              )}
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Buckets</span>
                <span className="font-mono text-text-primary">{BUCKETS}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Entries</span>
                <span className="font-mono text-text-primary">{Object.keys(entries).length}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Put/Get</span>
                <span className="font-mono text-text-primary">O(1) avg</span>
              </div>
            </div>
            {output.length > 0 && <p className="text-sm leading-6 text-slate-800" role="status">{output[0]}</p>}
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">State</div>
              <pre className="font-mono text-xs text-text-primary bg-slate-50 p-2 rounded overflow-auto max-h-40">
                {JSON.stringify(entries, null, 2)}
              </pre>
            </div>
            <div className="flex gap-2 mt-4">
              <Button variant="outline" size="sm" onClick={reset}>
                <RefreshCw size={12} /> Reset
              </Button>
            </div>
            {error && (
              <div className="mt-2 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5 text-xs text-rose-600">
                {error}
              </div>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
};

export default HashTableLab;
