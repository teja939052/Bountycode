import { useId, useLayoutEffect, useRef, useState } from "react";
import gsap from "gsap";

export type HashRoute = {
  key: string;
  bucket: number;
  operation: "put" | "get" | "delete";
  comparisons: string[];
  result: string;
};

/** An illustrative routing diagram, not a physical runtime memory layout. */
export default function HashRouteAnimation({ route, bucketCount }: { route: HashRoute; bucketCount: number }) {
  const id = useId().replace(/:/g, "");
  const path = useRef<SVGPathElement>(null);
  const token = useRef<SVGGElement>(null);
  const timeline = useRef<gsap.core.Timeline | null>(null);
  const [replay, setReplay] = useState(0);
  const [paused, setPaused] = useState(false);
  const y = 28 + route.bucket * 28;
  const d = `M 34 154 C 72 154, 90 154, 117 154 C 180 154, 188 ${y}, 271 ${y}`;
  useLayoutEffect(() => {
    if (!path.current || !token.current) return;
    const line = path.current;
    const dot = token.current;
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    const length = line.getTotalLength?.();
    if (!length || reduced) {
      gsap.set(dot, { x: 271, y, opacity: 1 });
      return;
    }
    const cursor = { fraction: 0 };
    const draw = () => {
      const p = line.getPointAtLength(length * cursor.fraction);
      gsap.set(dot, { x: p.x, y: p.y, opacity: 1 });
    };
    draw();
    const tl = gsap.timeline({ paused: true });
    tl.to(cursor, { fraction: 1, duration: 1.35, ease: "power2.inOut", onUpdate: draw });
    timeline.current = tl;
    tl.play();
    return () => { tl.kill(); timeline.current = null; };
  }, [route, y, replay]);
  function restart() { setPaused(false); setReplay(n => n + 1); }
  return <figure className="my-4 rounded-xl border border-slate-200 bg-white p-3 sm:p-4">
    <figcaption className="text-base font-semibold text-slate-900">Follow the key to its bucket</figcaption>
    <p className="mt-1 text-sm leading-6 text-slate-700">The same key always follows the same rule while the bucket count is unchanged. The stored key itself is not replaced by the bucket number.</p>
    <svg className="mt-2 w-full max-h-80" viewBox="0 0 330 308" role="img" aria-label={`Key ${route.key} travels to bucket ${route.bucket}`}>
      <defs><marker id={id} markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7" fill="none" stroke="#0d9488" strokeWidth="1.1"/></marker></defs>
      {Array.from({ length: bucketCount }, (_, i) => <g key={i}>
        <path d={`M117 154 C180 154,188 ${28+i*28},271 ${28+i*28}`} fill="none" stroke="#e2e8f0" strokeWidth="1.1"/>
        <circle cx="284" cy={28+i*28} r="10" fill={i===route.bucket?"#ccfbf1":"#f8fafc"} stroke={i===route.bucket?"#0d9488":"#cbd5e1"}/>
        <text x="284" y={32+i*28} textAnchor="middle" fontSize="11" fill="#0f172a">{i}</text>
      </g>)}
      <path ref={path} d={d} fill="none" stroke="#0d9488" strokeWidth="1.6" strokeLinecap="round" markerEnd={`url(#${id})`}/>
      <circle cx="34" cy="154" r="15" fill="#eff6ff" stroke="#60a5fa" />
      <text x="34" y="158" textAnchor="middle" fontSize="10" fill="#1d4ed8">Key</text>
      <circle cx="117" cy="154" r="23" fill="#fff" stroke="#0d9488" strokeWidth="1.2"/>
      <text x="117" y="151" textAnchor="middle" fontSize="10" fontWeight="600" fill="#0f766e">Index</text>
      <text x="117" y="163" textAnchor="middle" fontSize="9" fill="#475569">rule</text>
      <g ref={token} opacity="0"><circle r="6" fill="#f59e0b" stroke="#fff" strokeWidth="1.5"/></g>
    </svg>
    <p className="text-sm font-medium leading-6 text-slate-900">Key “{route.key}” → bucket {route.bucket}</p>
    {route.operation==="get" && <p className="text-sm leading-6 text-slate-700">Keys compared in that bucket: {route.comparisons.length ? route.comparisons.join(" → ") : "none (empty bucket)"}</p>}
    <p className="mt-1 text-sm leading-6 text-slate-700" role="status">{route.result}</p>
    <div className="mt-3 flex flex-wrap gap-2">
      <button type="button" className="min-h-11 rounded-lg border px-3 text-sm font-medium" onClick={restart}>Replay route</button>
      <button type="button" className="min-h-11 rounded-lg border px-3 text-sm font-medium" onClick={() => { if (!timeline.current) return; const next = !paused; timeline.current.paused(next); setPaused(next); }}>{paused?"Resume":"Pause"}</button>
    </div>
  </figure>;
}
