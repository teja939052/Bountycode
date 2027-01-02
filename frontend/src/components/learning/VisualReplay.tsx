import {useEffect, useId, useState,type KeyboardEvent} from "react";
import type {PracticeFrame, VisualGraphic} from "../../services/api/releasedPractice";
import "./visualReplay.css";
import {DEFAULT_SCENE_SPEED,SCENE_SPEEDS,useScenePlayback} from "./useScenePlayback";

function Graphic({visual}: {visual: VisualGraphic}) {
  const marker = useId().replace(/:/g, "");
  if (visual.kind === "board") return <div className="vr-board-scroll">
    <table className="vr-board" aria-label={visual.label}>
      <thead><tr><th scope="col">Row / column</th>{visual.rows[0]?.map((_,column)=><th scope="col" key={column}>{column}</th>)}</tr></thead>
      <tbody>{visual.rows.map((row,r)=><tr key={r}><th scope="row">{r}</th>{row.map((value,c)=>{
        const position=visual.path?.findIndex(([pr,pc])=>pr===r&&pc===c)??-1;
        const active=visual.active?.[0]===r&&visual.active[1]===c;
        const selected=visual.selected?.some(([sr,sc])=>sr===r&&sc===c)??false;
        return <td key={c} data-active={active} data-selected={position>=0||selected}
          aria-label={`Row ${r}, column ${c}: ${value}${position>=0?", path step "+(position+1):""}${active?", checking":""}`}>
          <strong>{value}</strong>{position>=0&&<small>{position+1}</small>}
        </td>;
      })}</tr>)}</tbody>
    </table>
  </div>;
  if (visual.kind === "indexed_array") return <div className="vr-array" role="group" aria-label={visual.label}>
    {visual.items.map((v,i)=><div key={i} className="vr-slot" data-changed={visual.changed.includes(i)}>
      <strong>{v}</strong><span>Index {i}</span>
    </div>)}
  </div>;
  if (visual.kind === "table") return <div className="vr-table-scroll"><table className="vr-data-table" aria-label={visual.label}>
    {visual.stage&&<caption>{visual.stage}</caption>}
    <thead><tr>{visual.headers.map((header,index)=><th scope="col" key={index}>{header}</th>)}</tr></thead>
    <tbody>{visual.rows.map((row,index)=><tr key={visual.row_ids?.[index]!==undefined?visual.row_ids[index]+":"+index:index}>{row.map((value,column)=><td key={column}>{value}</td>)}</tr>)}</tbody>
  </table></div>;
  if (visual.kind === "network") {
    const nodes = new Map(visual.nodes.map(n=>[n.id,n]));
    return <svg className="vr-svg" viewBox="0 0 360 210" role="img"
      aria-label={"Connections. "+visual.edges.map(e=>e.from+" to "+e.to).join(", ")}>
      <defs><marker id={marker} markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 Z" fill="#64748b"/></marker></defs>
      {visual.edges.map((e,i)=>{
        const a=nodes.get(e.from), b=nodes.get(e.to);
        if (!a||!b) return null;
        const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy);
        const path=d===0 ? `M ${a.x-12} ${a.y-12} C ${a.x-40} ${a.y-36}, ${a.x+40} ${a.y-36}, ${a.x+12} ${a.y-12}`
          : `M ${a.x+dx/d*18} ${a.y+dy/d*18} L ${b.x-dx/d*21} ${b.y-dy/d*21}`;
        return <path key={i} d={path} stroke="#64748b" strokeWidth="1.8" fill="none" markerEnd={visual.directed?`url(#${marker})`:undefined}/>;
      })}
      {visual.nodes.map(n=><g key={n.id} transform={`translate(${n.x} ${n.y})`} className="vr-node" data-status={n.status??"idle"}>
        <circle r="17"/><text textAnchor="middle" dominantBaseline="central">{n.label}</text>
      </g>)}
    </svg>;
  }
  if (visual.kind === "coordinates") return <svg className="vr-svg" viewBox="0 0 360 210" role="img" aria-label={`Point (${visual.x}, ${visual.y})`}>
    <path d="M20 105 H340 M180 10 V200" stroke="#64748b" strokeWidth="1.5"/>
    <circle cx={180+visual.x/visual.extent*150} cy={105-visual.y/visual.extent*90} r="7" fill="#0f766e"/>
    <text x="22" y="20" fill="#334155">Point ({visual.x}, {visual.y})</text>
  </svg>;
  if (visual.kind === "analytical_growth") return <AnalyticalGrowth visual={visual}/>;
  return <svg className="vr-svg" viewBox="0 0 220 220" role="img" aria-label={`Clock hands at ${visual.hour} and ${visual.minute} degrees`}>
    <circle cx="110" cy="110" r="96" fill="#fff" stroke="#64748b" strokeWidth="2"/>
    {Array.from({length:12},(_,i)=><text key={i} x={110+78*Math.sin(i*Math.PI/6)} y={110-78*Math.cos(i*Math.PI/6)} textAnchor="middle" dominantBaseline="central" fill="#334155">{i||12}</text>)}
    <path d="M110 110 V58" stroke="#334155" strokeWidth="5" strokeLinecap="round" transform={`rotate(${visual.hour} 110 110)`}/>
    <path d="M110 110 V35" stroke="#0f766e" strokeWidth="3" strokeLinecap="round" transform={`rotate(${visual.minute} 110 110)`}/>
    <circle cx="110" cy="110" r="4" fill="#0f766e"/>
  </svg>;
}

function AnalyticalGrowth({visual}:{visual:Extract<VisualGraphic,{kind:"analytical_growth"}>}){
  const {series,focus,label,unit}=visual;
  const points=series.flatMap(s=>s.points);
  const xmax=Math.max(1,...points.map(p=>p.n)),ymax=Math.max(1,...points.map(p=>p.value));
  const x=(n:number)=>48+286*n/xmax,y=(value:number)=>170-140*value/ymax;
  const colors=["#0f766e","#9a3412","#1d4ed8","#7e22ce"];
  return <figure className="vr-growth" aria-label={label}>
    <figcaption>{label} <span>Analytical model · not measured time</span></figcaption>
    <svg className="vr-svg" viewBox="0 0 360 207" role="img" aria-label={`${label}; horizontal input size n, vertical ${unit}. See exact values below.`}>
      <path d="M48 30 V170 H334" fill="none" stroke="#64748b" strokeWidth="1.5"/>
      {[0,0.5,1].map(f=><g key={f}><line x1="48" x2="334" y1={y(ymax*f)} y2={y(ymax*f)} stroke="#cbd5e1" strokeDasharray="3 3"/><text x="42" y={y(ymax*f)+4} textAnchor="end" fontSize="10" fill="#334155">{Number((ymax*f).toFixed(1))}</text></g>)}
      {[0,0.5,1].map(f=><text key={f} x={x(xmax*f)} y="185" fontSize="10" textAnchor="middle" fill="#334155">{Number((xmax*f).toFixed(1))}</text>)}
      <text x="191" y="201" textAnchor="middle" fontSize="11" fill="#334155">Input size n</text>
      <text x="48" y="19" fontSize="10" fill="#334155">{unit}</text>
      {focus>=0&&focus<=xmax&&<line x1={x(focus)} x2={x(focus)} y1="30" y2="170" stroke="#64748b" strokeDasharray="2 3"/>}
      {series.map((s,i)=><g key={s.name}>
        <polyline points={s.points.map(p=>`${x(p.n)},${y(p.value)}`).join(" ")} fill="none" stroke={colors[i%colors.length]} strokeWidth="2.5" strokeDasharray={i%2?"6 3":undefined}/>
        {s.points.filter(p=>p.n===focus).map(p=><circle key={p.n} cx={x(p.n)} cy={y(p.value)} r="4" fill={colors[i%colors.length]} stroke="white" strokeWidth="1"/>)}
      </g>)}
    </svg>
    <dl className="vr-growth-legend">{series.map((s,i)=><div key={s.name}>
      <dt><span style={{backgroundColor:colors[i%colors.length]}} aria-hidden="true"/>{s.name}</dt>
      <dd>{s.formula}; at n = {focus}: {s.points.find(p=>p.n===focus)?.value??"—"} {unit.toLowerCase()}</dd>
    </div>)}</dl>
    <details><summary>Exact curve values</summary><div className="vr-table-scroll"><table className="vr-data-table" aria-label={`${label}: exact mathematical values`}><thead><tr><th scope="col">n</th>{series.map(s=><th key={s.name} scope="col">{s.name}</th>)}</tr></thead><tbody>
      {[...new Set(points.map(p=>p.n))].sort((a,b)=>a-b).map(n=><tr key={n}><th scope="row">{n}</th>{series.map(s=><td key={s.name}>{s.points.find(p=>p.n===n)?.value??"—"}</td>)}</tr>)}
    </tbody></table></div></details>
  </figure>;
}

type Props={frames:PracticeFrame[];title:string;source?:string;extra?:(PracticeFrame[]|null)[];extraLabels?:string[]; resume?:{index:number;speed:number};onCursorChange?:(cursor:{index:number;speed:number})=>void};
type ReplayGroup={id:string;label:string;frames:PracticeFrame[]};

/** Group IDs are original hint slots, not positions in the filtered tab list. */
export default function VisualReplay({frames,title,source,extra=[],extraLabels=[],resume,onCursorChange}:Props) {
  const [selected,setSelected]=useState("problem");
  const [speed,setSpeed]=useState(()=>resume&&SCENE_SPEEDS.some(value=>value===resume.speed)?resume.speed:DEFAULT_SCENE_SPEED);
  const groups:ReplayGroup[]=[{id:"problem",label:"Problem",frames},...extra.flatMap((f,i)=>f?.length?[{id:"hint:"+i,label:extraLabels[i]??("Hint "+(i+1)),frames:f}]:[])];
  const active=groups.find(g=>g.id===selected)??groups[0];
  useEffect(()=>{
    if (selected!==active.id) setSelected(active.id);
  },[selected,active.id]);
  if (!active.frames.length) return null;
  // A replaced trace (even one with the same length) is a new semantic
  // sequence. Remount its local player to cancel pending callbacks and avoid
  // transferring an old cursor into different authored content.
  const sequenceKey=JSON.stringify([active.id,source,active.frames]);
  return <section className="vr-panel" aria-label={title}>
    <div className="vr-heading"><h3>{title}</h3><span>Illustration</span></div>
    {groups.length>1&&<div className="vr-tabs" role="group" aria-label="Illustration selection">
      {groups.map(g=><button key={g.id} type="button" aria-pressed={g.id===active.id}
        onClick={()=>setSelected(g.id)}>{g.label}</button>)}
    </div>}
    <ReplayPlayer key={sequenceKey} frames={active.frames} source={source} speed={speed} setSpeed={setSpeed} initialPosition={active.id==="problem"?resume?.index:undefined} onCursorChange={active.id==="problem"?onCursorChange:undefined}/>
  </section>;
}


// A displayed-state diff, not an inferred memory write or runtime event.
// When a table has no stable row identity, avoid attributing updates to rows.
function graphicChanges(before:PracticeFrame,after:PracticeFrame){
  const left=[...(before.visual?[before.visual]:[]),...(before.visuals??[])];
  const right=[...(after.visual?[after.visual]:[]),...(after.visuals??[])];
  const changes:string[]=[];
  for(let i=0;i<Math.max(left.length,right.length);i++){
    const a=left[i],b=right[i];
    if(JSON.stringify(a)===JSON.stringify(b))continue;
    if(a?.kind==="table"&&b?.kind==="table"&&a.label===b.label&&a.rows.length===1&&b.rows.length===1&&
      new Set(a.headers).size===a.headers.length&&new Set(b.headers).size===b.headers.length&&
      a.headers.length===a.rows[0].length&&b.headers.length===b.rows[0].length&&
      JSON.stringify(a.row_ids??null)===JSON.stringify(b.row_ids??null)){
      const entries=new Set([...a.headers,...b.headers]);
      const exact=[...entries].flatMap(header=>{
        const ai=a.headers.indexOf(header),bi=b.headers.indexOf(header);
        if(ai<0)return [`${header}: added ${b.rows[0][bi]}`];
        if(bi<0)return [`${header}: removed ${a.rows[0][ai]}`];
        return a.rows[0][ai]===b.rows[0][bi]?[]:[`${header}: ${a.rows[0][ai]} → ${b.rows[0][bi]}`];
      });
      if(exact.length){changes.push(...exact);continue;}
    }
    const kind=(b??a)?.kind.replaceAll("_"," ")??"graphic";
    changes.push(!a?`${kind} added`:!b?`${kind} removed`:a.kind!==b.kind?`${a.kind} replaced by ${b.kind}`:`${kind} snapshot changed`);
  }
  return changes;
}
function displayedChanges(previous:PracticeFrame,frame:PracticeFrame){
  const label=(name:string)=>frame.layout==="array"&&/^\d+$/.test(name)?"Index "+name:name;
  const changes=[
    ...frame.cells.flatMap(cell=>{
      const before=previous.cells.find(item=>item.label===cell.label);
      if(!before)return [`${label(cell.label)}: added ${cell.value}${cell.active?", active":""}`];
      const values=before.value!==cell.value?[`${label(cell.label)}: ${before.value} → ${cell.value}`]:[];
      if((before.active===true)!==(cell.active===true))values.push(`${label(cell.label)}: ${cell.active?"entered":"left"} active state`);
      return values;
    }),
    ...previous.cells.filter(cell=>!frame.cells.some(item=>item.label===cell.label)).map(cell=>`${label(cell.label)}: removed ${cell.value}`),
    ...graphicChanges(previous,frame),
  ];
  if(!changes.length&&previous.source_line!==frame.source_line&&frame.source_line!==undefined)changes.push(`Source line ${frame.source_line} highlighted`);
  return changes;
}

function ReplayPlayer({frames:active,source,speed,setSpeed,initialPosition,onCursorChange}:{frames:PracticeFrame[];source?:string;speed:number;setSpeed:(value:number)=>void;initialPosition?:number;onCursorChange?:(cursor:{index:number;speed:number})=>void}) {
  const workspaceId=useId().replace(/:/g,"");
  const [mobileView,setMobileView]=useState<"state"|"source">("state");
  function moveMobileView(event:KeyboardEvent<HTMLButtonElement>,current:"state"|"source"){
    const next=event.key==="Home"?"state":event.key==="End"?"source":event.key==="ArrowRight"?(current==="state"?"source":"state"):event.key==="ArrowLeft"?(current==="source"?"state":"source"):undefined;
    if(!next||!source)return;
    event.preventDefault();setMobileView(next);document.getElementById(workspaceId+"-"+next+"-tab")?.focus();
  }
  const {index,playing,seek,toggle}=useScenePlayback(active.length,speed,true,initialPosition);
  useEffect(()=>{onCursorChange?.({index,speed});},[index,speed,onCursorChange]);
  const frame=active[index], previous=active[index-1];
  const changed=previous?displayedChanges(previous,frame):[];
  const changeSummary=changed.slice(0,8).join("; ")+(changed.length>8?`; ${changed.length-8} more displayed changes`:"");
  return <div className="vr-player" role="group" aria-label="Replay keyboard controls" tabIndex={0}
    onKeyDown={event=>{
      if(event.target!==event.currentTarget||event.altKey||event.ctrlKey||event.metaKey)return;
      const positions:Record<string,number>={ArrowLeft:index-1,ArrowRight:index+1,Home:0,End:active.length-1};
      if(event.key in positions){event.preventDefault();seek(positions[event.key]);}
      else if(event.key===" "){event.preventDefault();toggle();}
    }}>
    <p className="vr-caption" aria-live={playing?"off":"polite"}>{frame.caption}</p>
    {active.length>1&&<p className="vr-change" aria-live={playing?"off":"polite"}>
      <strong>Step {index+1} of {active.length}</strong>
      <span>{changed.length ? `Changed · ${changeSummary}` : index===0 ? "Starting state" : "No displayed state changed in this step"}</span>
    </p>}
    {source&&<div className="vr-mobile-tabs" role="tablist" aria-label="Notebook view">
      <button type="button" id={workspaceId+"-state-tab"} role="tab" tabIndex={mobileView==="state"?0:-1} aria-selected={mobileView==="state"} aria-controls={workspaceId+"-state"} onKeyDown={event=>moveMobileView(event,"state")} onClick={()=>setMobileView("state")}>State</button>
      <button type="button" id={workspaceId+"-source-tab"} role="tab" tabIndex={mobileView==="source"?0:-1} aria-selected={mobileView==="source"} aria-controls={workspaceId+"-source"} onKeyDown={event=>moveMobileView(event,"source")} onClick={()=>setMobileView("source")}>Source</button>
    </div>}
    <div className={source?"vr-workspace vr-workspace-code":"vr-workspace"} data-mobile-view={mobileView}>
    {source&&<pre id={workspaceId+"-source"} role="tabpanel" aria-labelledby={workspaceId+"-source-tab"} className="vr-source" aria-label="Authored source with current line highlighted"><code>{source.split("\n").map((line,i)=><span key={i} data-active={frame.source_line===i+1}><b>{i+1}</b>{line||" "}</span>)}</code></pre>}
    <div id={workspaceId+"-state"} role={source?"tabpanel":undefined} aria-labelledby={source?workspaceId+"-state-tab":undefined} className="vr-canvas" data-layout={frame.layout}>
      {frame.visual&&<Graphic visual={frame.visual}/>}
      {frame.visuals?.map((visual,visualIndex)=><Graphic key={visualIndex} visual={visual}/>)}
      <div className="vr-cells" role={frame.layout==="array"?"group":undefined} aria-label={frame.layout==="array"?"Ordered values":undefined} tabIndex={frame.layout==="array"?0:undefined}>
        {frame.cells.map((c,i)=><div key={c.label} className="vr-cell" data-active={c.active===true} data-changed={!!previous&&!previous.cells.some(p=>p.label===c.label&&p.value===c.value&&(p.active===true)===(c.active===true))}>
          <span>{c.label}{c.active===true?" · active":""}</span><strong>{c.value}</strong>
          {(frame.layout==="flow"||frame.layout==="timeline")&&i<frame.cells.length-1&&<i className="vr-arrow" aria-hidden="true">→</i>}
        </div>)}
      </div>
    </div>
    </div>
    {active.length>1&&<nav className="vr-controls" aria-label="Illustration playback">
      <button type="button" disabled={index===0} onClick={()=>seek(index-1)}>Previous</button>
      <button type="button" onClick={toggle}>{playing?"Pause":index===active.length-1?"Replay":"Play"}</button>
      <button type="button" disabled={index===active.length-1} onClick={()=>seek(index+1)}>Next</button>
      <button type="button" disabled={index===0&&!playing} onClick={()=>seek(0)}>Reset</button>
      <label>Speed <select aria-label="Speed" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{SCENE_SPEEDS.map(n=><option key={n} value={n}>{n}×</option>)}</select></label>
      <span aria-live={playing?"off":"polite"}>{index+1} / {active.length}</span>
      <input aria-label="Jump to illustration step" type="range" min={0} max={active.length-1} value={index} onChange={e=>seek(Number(e.target.value))}/>
    </nav>}
    <p className="vr-keyboard-help">Focus the replay to use ← / → to step, Home / End to seek, and Space to play or pause.</p>
  </div>;
}
