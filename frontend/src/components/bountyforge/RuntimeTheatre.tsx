import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";
import type { CompilerRuntimeTrace, ParsedSyntaxEvidence, VisualEvent } from "../../services/compilerVisualization";
import {DEFAULT_SCENE_SPEED, SCENE_SPEEDS, useScenePlayback} from "../learning/useScenePlayback";
import {observedLinePath} from "../../utils/runtimeEvidence.mjs";

type RuntimeTheatreProps = {
  trace: CompilerRuntimeTrace;
  source?: string;
};

type TheatreScene = {
  variables: Array<[string, string | number]>;
  locals: Array<{frame:string;fn:string;name:string;value?:string}>;
  allocations: number[];
  calls: string[];
  reads: number;
  outputs: string[];
  observationEvents: number;
};

function sceneAt(events: VisualEvent[], index: number): TheatreScene {
  const variables = new Map<string, string | number>();
  const locals = new Map<string, TheatreScene["locals"][number]>();
  const allocations: number[] = [];
  const calls: string[] = [];
  let reads = 0;
  const outputs: string[] = [];
  let observationEvents = 0;
  events.slice(0, index + 1).forEach((item) => {
    if (item.kind === "variable-write" && typeof item.payload?.name === "string") {
      const value = item.payload.value;
      if (typeof value === "string" || typeof value === "number") variables.set(item.payload.name, value);
    }
    if (item.kind === "operation" && (item.payload?.phase === "local-observation" || item.payload?.phase === "local-removed") &&
        typeof item.payload.frame === "string" && typeof item.payload.function === "string" && typeof item.payload.name === "string") {
      const frame=item.payload.frame, fn=item.payload.function, name=item.payload.name;
      const value=item.payload.value, phase=item.payload.phase;
      if (phase === "local-removed" || typeof value === "string")
        locals.set(JSON.stringify([frame,name]),{frame,fn,name,...(phase === "local-observation" && typeof value === "string" ? {value}: {})});
    }
    if (item.kind === "allocation") {
      const size = item.payload?.size ?? item.payload?.length;
      if (typeof size === "number") allocations.push(size);
    }
    if (item.kind === "call") calls.push(item.label.replace(/^Observed\s+/i, ""));
    if (item.kind === "memory-read") reads += 1;
    if (item.kind === "output" && item.payload?.value !== undefined) outputs.push(String(item.payload.value));
    if (item.kind === "operation") observationEvents += 1;
  });
  return { variables: [...variables.entries()], locals:[...locals.values()], allocations, calls, reads, outputs, observationEvents };
}

function kindTone(kind: VisualEvent["kind"]): string {
  if (kind === "diagnostic") return "border-[#f1d5a4] bg-[#fffaf0] text-[#8a5a22]";
  if (kind === "output") return "border-[#b9d9c3] bg-[#f4fbf5] text-[#1f7a5c]";
  if (kind === "memory-read" || kind === "allocation") return "border-[#cbdcf2] bg-[#f5f9ff] text-[#315d8f]";
  return "border-[#dbe9df] bg-white text-[#526158]";
}

function EventLens({ event, playing }: { event: VisualEvent; playing: boolean }) {
  const title = event.payload?.phase === "local-observation" ? "Local value observed"
    : event.payload?.phase === "local-removed" ? "Local no longer present at callback"
    : event.payload?.phase === "line-before" ? "Line reached before execution"
    : event.kind === "variable-write"
    ? "Variable state changed"
    : event.kind === "memory-read"
      ? "Memory was read"
      : event.kind === "allocation"
        ? "Memory was allocated"
        : event.kind === "output"
          ? "Output was produced"
          : event.kind === "diagnostic"
            ? "The lens found a diagnostic"
            : event.kind === "call"
              ? "A call was observed"
            : "Execution advanced";
  return (
    <div className={`rounded-2xl border p-4 ${kindTone(event.kind)}`} aria-live={playing ? "off" : "polite"}>
      <div className="flex items-center justify-between gap-3">
        <p className="text-[11px] font-black uppercase tracking-[0.16em]">{title}</p>
        {event.line && <span className="font-mono text-[10px] opacity-70">line {event.line}</span>}
      </div>
      <p className="mt-2 text-sm font-bold">{event.label}</p>
      {event.payload && <p className="mt-1 break-words font-mono text-xs opacity-80">{Object.entries(event.payload).map(([key, value]) => `${key}=${value}`).join(" · ")}</p>}
    </div>
  );
}

export default function RuntimeTheatre({ trace, source }: RuntimeTheatreProps) {
  // Content replacement must cancel the old clock even for equal-length traces.
  return <RuntimePlayback key={JSON.stringify([trace, source])} trace={trace} source={source} />;
}

function ParsedSyntaxPanel({syntax,sourceLines,activeLine}:{syntax:ParsedSyntaxEvidence;sourceLines:string[];activeLine?:number}){
  const [selected,setSelected]=useState(0);
  const depth:number[]=[];
  for(const node of syntax.nodes)depth[node.id]=node.parent===null?0:(depth[node.parent]??0)+1;
  const node=syntax.nodes[selected],span=node?.span;
  const excerpt=span?sourceLines.slice(span.startLine-1,span.endLine).map((line,i,rows)=>
    line.slice(i===0?span.startColumn-1:0,i===rows.length-1?span.endColumn-1:undefined)).join("\n"):undefined;
  return <section className="mt-4 rounded-xl border border-[#cbdcf2] bg-[#f5f9ff] p-3" aria-label="Parsed Python abstract syntax tree">
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div><p className="font-bold text-sm text-[#315d8f]">Parsed Python AST</p><p className="mt-1 text-xs text-[#526158]">CPython parser · {syntax.nodes.length} nodes{syntax.truncated?" · bounded prefix":""}. Structure, not execution or proof of successful compilation.</p></div>
      <span className="rounded border border-[#cbdcf2] bg-white px-2 py-1 text-[10px] text-[#315d8f]">{syntax.evidence}</span>
    </div>
    <p className="mt-2 text-xs text-[#526158]">Blue rows overlap the recorded source line; this does not prove that a node executed. Select a node to inspect its parser span.</p>
    <div className="mt-2 grid gap-3 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
      <ol className="max-h-56 space-y-1 overflow-auto rounded-lg border border-[#cbdcf2] bg-white p-2" aria-label="AST parent and child nodes">
        {syntax.nodes.map(item=>{
          const location=item.span;
          const overlaps=activeLine!==undefined&&location!==undefined&&activeLine>=location.startLine&&(activeLine<location.endLine||activeLine===location.endLine&&location.endColumn>1);
          return <li key={item.id} style={{paddingLeft:Math.min(depth[item.id],8)*9}}><button type="button" aria-label={`Inspect ${item.kind} ${item.field}${location?` at ${location.startLine}:${location.startColumn}`:""}`} aria-pressed={selected===item.id} onClick={()=>setSelected(item.id)}
            className={"flex w-full flex-wrap items-baseline gap-x-2 rounded px-2 py-1 text-left font-mono text-xs "+(selected===item.id?"ring-1 ring-[#315d8f] ":"")+(overlaps?"bg-[#e0ecfb] text-[#23456e]":"text-[#526158] hover:bg-[#f5f9ff]")}>
            <span className="font-bold">{item.kind}</span><span>{item.field}</span>{location&&<span className="text-[10px]">{location.startLine}:{location.startColumn}–{location.endLine}:{location.endColumn}</span>}
          </button></li>;
        })}
      </ol>
      <div className="min-w-0 text-xs">
        <p className="font-mono font-bold text-[#315d8f]">{node?.kind} · {node?.field}</p>
        {span?<><p className="mt-1 text-[#526158]">Source {span.startLine}:{span.startColumn} to {span.endLine}:{span.endColumn} (end exclusive)</p><pre aria-label="Selected parser source span" className="mt-2 max-h-44 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-[#17211b] p-2 font-mono text-[#e7f4ea]">{excerpt}</pre></>:<p className="mt-2 text-[#526158]">The parser supplied no source span for this structural node.</p>}
      </div>
    </div>
  </section>;
}

function ObservedControlFlow({events,index,seek,sourceLines}:{events:VisualEvent[];index:number;seek:(index:number)=>void;sourceLines?:string[]}){
  const path=useMemo(()=>observedLinePath(events,index),[events,index]);
  if(!events.some(event=>event.kind==="operation"&&event.payload?.phase==="line-before"))return null;
  const recent=path.visits.slice(-8);
  return <section className="mt-4 rounded-xl border border-[#dbe9df] bg-[#fbfdfb] p-3" aria-label="Observed source control flow">
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div><p className="text-sm font-bold text-[#17211b]">Observed line path</p><p className="mt-1 text-xs text-[#526158]">Only recorded before-line callbacks. The arrows connect consecutive observations within an activation; they are not unobserved branches or CPU operations.</p></div>
      <span className="rounded border border-[#b9d9c3] bg-white px-2 py-1 font-mono text-xs text-[#1f7a5c]">{path.visits.length} line visits</span>
    </div>
    {recent.length===0?<p className="mt-3 text-xs text-[#718077]">No line callback reached at this step.</p>:<>
      <ol className="mt-3 space-y-2" aria-label="Latest eight observed line visits">
        {recent.map((visit,position)=><li key={visit.step} className="flex min-w-0 items-center gap-2">
          <div aria-hidden="true" className="w-12 shrink-0 text-right font-mono text-xs text-[#718077]">{visit.fromLine===undefined?"first":`L${visit.fromLine} →`}</div>
          <button type="button" onClick={()=>seek(visit.step)} aria-current={position===recent.length-1?"step":undefined} aria-label={`Jump to observed line ${visit.line}, event ${visit.step+1}, ${visit.frame}`}
            className={"min-w-0 flex-1 rounded-lg border p-2 text-left "+(position===recent.length-1?"border-[#1f7a5c] bg-[#f4fbf5]":"border-[#dbe9df] bg-white hover:border-[#1f7a5c]")}>
            <span className="block break-words font-mono text-xs font-bold text-[#1f7a5c]">L{visit.line} · {visit.functionName} · {visit.frame}</span>
            {sourceLines?.[visit.line-1]!==undefined&&<span className="mt-1 block whitespace-pre-wrap break-words font-mono text-xs text-[#526158]">{sourceLines[visit.line-1]}</span>}
          </button>
        </li>)}
      </ol>
      {path.edges.length>0&&<div className="mt-3 overflow-x-auto"><p className="mb-2 text-xs font-bold text-[#526158]">Latest observed transitions · counts so far</p>
        <table className="w-full text-left text-xs"><thead><tr className="border-b border-[#dbe9df] text-[#718077]"><th scope="col" className="p-1">Lines</th><th scope="col" className="p-1">Activation</th><th scope="col" className="p-1 text-right">Visits</th></tr></thead>
          <tbody>{path.edges.slice(0,8).map(edge=><tr key={JSON.stringify([edge.frame,edge.functionName,edge.fromLine,edge.toLine])} className="border-b border-[#e3ece5]"><th scope="row" className="p-1 font-mono"><button type="button" onClick={()=>seek(edge.lastStep)} className="rounded px-1 py-1 text-[#315d8f] hover:underline" aria-label={`Jump to latest observed transition from line ${edge.fromLine} to ${edge.toLine}, ${edge.frame}`}>L{edge.fromLine} → L{edge.toLine}</button></th><td className="p-1 break-words font-mono text-[#526158]">{edge.functionName} · {edge.frame}</td><td className="p-1 text-right font-mono font-bold">{edge.count}</td></tr>)}</tbody>
        </table>
      </div>}
    </>}
  </section>;
}

function RuntimePlayback({ trace, source }: RuntimeTheatreProps) {
  const [speed, setSpeed] = useState(DEFAULT_SCENE_SPEED);
  const {index, playing, seek, toggle, reset} = useScenePlayback(trace.events.length, speed);
  const event = trace.events[index];
  const sourceLines = useMemo(() => source?.split(/\r\n|\r|\n/), [source]);
  const sourceLine = event?.line && sourceLines ? sourceLines[event.line - 1] : undefined;
  const scene = useMemo(() => sceneAt(trace.events, index), [trace.events, index]);
  const diagnostics = useMemo(() => trace.events.filter((item) => item.kind === "diagnostic"), [trace.events]);

  if (!event) return null;
  return (
    <div className="mt-5 border-t border-[#e3ece5] pt-4" role="region" aria-label="BountyForge runtime theatre" tabIndex={0}
      onKeyDown={event => {
        if (event.target !== event.currentTarget || event.altKey || event.ctrlKey || event.metaKey) return;
        if (event.key === "ArrowLeft") seek(index - 1);
        else if (event.key === "ArrowRight") seek(index + 1);
        else if (event.key === "Home") reset();
        else if (event.key === "End") seek(trace.events.length - 1);
        else if (event.key === " ") toggle();
        else return;
        event.preventDefault();
      }}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-[#1f7a5c]">Actual runtime evidence · Memory Theatre</p>
          <p className="mt-1 text-xs text-[#526158]">{trace.events.length} bounded events · {trace.executionMs.toFixed(1)} ms · {trace.truncated ? "truncated" : trace.complete ? "complete" : "partial"}</p>
        </div>
        <span className="rounded-full border border-[#b9d9c3] bg-[#f4fbf5] px-2.5 py-1 text-[10px] font-black text-[#1f7a5c]">{trace.evidence}</span>
      </div>
      {sourceLines && <div className="mt-3 rounded-xl border border-[#dbe9df] bg-[#fbfdfb] p-3">
        <p className="text-xs font-bold text-[#526158]">Recorded source location</p>
        {sourceLine !== undefined ? <pre aria-label="Recorded source line" className="mt-2 overflow-x-auto whitespace-pre-wrap rounded-lg bg-[#17211b] p-3 font-mono text-xs text-[#e7f4ea]">{event.line}: {sourceLine}</pre>
          : <p className="mt-2 text-xs text-[#526158]">No source coordinate was emitted for this event.</p>}
      </div>}
      {trace.parsedSyntax&&sourceLines&&<ParsedSyntaxPanel syntax={trace.parsedSyntax} sourceLines={sourceLines} activeLine={event.line} />}
      <ObservedControlFlow events={trace.events} index={index} seek={seek} sourceLines={sourceLines} />
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <EventLens event={event} playing={playing} />
        <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4" aria-label="Runtime scene summary">
          <p className="text-[11px] font-black uppercase tracking-[0.16em] text-[#718077]">Scene state</p>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl border border-[#dbe9df] bg-white p-2"><p className="font-mono text-lg font-black text-[#1f7a5c]">{scene.variables.length+scene.locals.length}</p><p className="text-[10px] font-bold text-[#718077]">observed values</p></div>
            <div className="rounded-xl border border-[#dbe9df] bg-white p-2"><p className="font-mono text-lg font-black text-[#315d8f]">{scene.reads}</p><p className="text-[10px] font-bold text-[#718077]">reported reads</p></div>
            <div className="rounded-xl border border-[#dbe9df] bg-white p-2"><p className="font-mono text-lg font-black text-[#8a5a22]">{scene.observationEvents}</p><p className="text-[10px] font-bold text-[#718077]">observation events</p></div>
            <div className="rounded-xl border border-[#dbe9df] bg-white p-2"><p className="font-mono text-lg font-black text-[#6a4c93]">{scene.calls.length}</p><p className="text-[10px] font-bold text-[#718077]">call events</p></div>
          </div>
        </div>
      </div>
      <p className="mt-3 text-xs text-[#526158]">Recorded observations do not establish live stack depth, variable scope or heap occupancy.</p>
      <div className="mt-3 grid gap-3 lg:grid-cols-[1fr_1fr]">
        <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
          <p className="text-[11px] font-black uppercase tracking-[0.16em] text-[#718077]">Latest observed variable writes</p>
          {scene.variables.length ? <div className="mt-3 flex flex-wrap gap-2">{scene.variables.map(([name, value]) => <div key={name} className="rounded-xl border border-[#cfe2d4] bg-white px-3 py-2"><span className="font-mono text-xs font-bold text-[#1f7a5c]">{name}</span><span className="ml-2 font-mono text-xs text-[#526158]">{value}</span></div>)}</div> : <p className="mt-3 text-xs text-[#718077]">No variable writes have occurred in this scene.</p>}
          {scene.locals.length>0&&<section aria-label="Observed locals by activation" className="mt-4"><p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">Latest local observations by activation · history, not a live stack</p><div className="mt-2 space-y-2">{scene.locals.map(local=><div key={JSON.stringify([local.frame,local.name])} className="rounded-lg border border-[#dbe9df] bg-white p-2 text-xs"><p className="break-words font-mono text-[#526158]">{local.fn} · {local.frame}</p><p className="break-words font-mono"><span className="font-bold text-[#1f7a5c]">{local.name}</span> · {local.value===undefined?<span>no longer present at callback</span>:local.value}</p></div>)}</div></section>}
          {scene.allocations.length > 0 && <div className="mt-4"><p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">Allocation reports</p><div className="mt-2 flex flex-wrap gap-2">{scene.allocations.map((length, cell) => <div key={`${cell}-${length}`} className="rounded-lg border border-[#cbdcf2] bg-[#f5f9ff] px-2.5 py-2 text-center"><span className="block font-mono text-sm font-black text-[#315d8f]">{length}</span><span className="text-[10px] text-[#718077]">reported size · allocation {cell + 1}</span></div>)}</div></div>}
          {scene.calls.length > 0 && <div className="mt-4"><p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">Observed call history</p><div className="mt-2 space-y-1">{scene.calls.slice(-8).map((call, callIndex) => <div key={`${call}-${callIndex}`} className="rounded-lg border border-[#ddcfee] bg-[#fbf7ff] px-2.5 py-2 font-mono text-xs text-[#6a4c93]">{Math.max(0, scene.calls.length - 8) + callIndex + 1}. {call}</div>)}</div></div>}
        </div>
        <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
          <p className="text-[11px] font-black uppercase tracking-[0.16em] text-[#718077]">Captured output events</p>
          <pre className="mt-3 min-h-16 whitespace-pre-wrap rounded-xl bg-[#17211b] p-3 font-mono text-xs text-[#e7f4ea]">{scene.outputs.join("") || "Waiting for output…"}</pre>
        </div>
      </div>
      {diagnostics.length > 0 && <section className="mt-4 rounded-2xl border border-[#f1d5a4] bg-[#fffaf0] p-4" aria-label="Observed runtime failure chain">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[11px] font-black uppercase tracking-[0.16em] text-[#8a5a22]">Observed runtime failure chain</p>
            <p className="mt-1 text-xs leading-5 text-[#6f5635]">Ordered only from diagnostic events emitted by this run. No static guess or AI explanation has been added.</p>
          </div>
          <span className="rounded-full border border-[#e8c681] px-2 py-1 text-[10px] font-black text-[#8a5a22]">runtime evidence</span>
        </div>
        <ol className="mt-3 space-y-2">
          {diagnostics.map((item, diagnosticIndex) => <li key={item.id}>
            <button type="button" onClick={() => { const target = trace.events.findIndex((candidate) => candidate.id === item.id); if (target >= 0) seek(target); }} className="w-full rounded-xl border border-[#f1d5a4] bg-white p-3 text-left hover:border-[#d6a553]">
              <span className="text-[11px] font-black text-[#8a5a22]">{diagnosticIndex + 1}. Observed diagnostic</span>
              <span className="mt-1 block text-sm font-bold text-[#17211b]">{item.label}</span>
              {item.line && <span className="mt-1 block font-mono text-[10px] text-[#718077]">Source line {item.line} · step {trace.events.findIndex((candidate) => candidate.id === item.id) + 1}</span>}
            </button>
          </li>)}
        </ol>
      </section>}
      <div className="mt-4" aria-label="Runtime evidence playback controls">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" disabled={index === 0} onClick={() => seek(index - 1)} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Previous runtime event"><ChevronLeft size={15} /></button>
          <button type="button" disabled={trace.events.length < 2} onClick={toggle} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]" aria-label={playing ? "Pause runtime evidence" : index === trace.events.length - 1 ? "Replay runtime evidence" : "Play runtime evidence"}>{playing ? <Pause size={14} /> : <Play size={14} />} {playing ? "Pause" : index === trace.events.length - 1 ? "Replay" : "Play"}</button>
          <button type="button" disabled={index === trace.events.length - 1} onClick={() => seek(index + 1)} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Next runtime event"><ChevronRight size={15} /></button>
          <button type="button" onClick={reset} className="rounded-lg border p-2 text-xs" disabled={index === 0 && !playing}>Reset runtime replay</button>
          <label className="text-xs">Playback speed <select value={speed} onChange={event => setSpeed(Number(event.target.value))} className="rounded border bg-white p-2">{SCENE_SPEEDS.map(value => <option key={value} value={value}>{value}×</option>)}</select></label>
          <span className="text-xs text-[#718077]" aria-live={playing ? "off" : "polite"}>Step {index + 1} / {trace.events.length}</span>
        </div>
        <input type="range" min="0" max={Math.max(0, trace.events.length - 1)} value={index} onChange={(next) => seek(Number(next.target.value))} className="mt-3 w-full accent-[#1f7a5c]" aria-label="Runtime evidence timeline" />
        <div className="mt-3 flex max-h-32 flex-wrap gap-2 overflow-y-auto" aria-label="Runtime evidence steps">{trace.events.slice(0, 64).map((item, itemIndex) => <button key={item.id} type="button" aria-pressed={index === itemIndex} onClick={() => seek(itemIndex)} className={`rounded-full border px-2.5 py-1 text-[11px] font-bold ${itemIndex === index ? "border-[#1f7a5c] bg-[#1f7a5c] text-white" : "border-[#dbe9df] text-[#526158] hover:border-[#1f7a5c]"}`}>{itemIndex + 1}. {item.kind}</button>)}</div>
        <p className="mt-2 text-xs text-[#526158]">Focus this replay to use Left/Right, Home/End and Space. Playback does not run the program again.</p>
      </div>
    </div>
  );
}
