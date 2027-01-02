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
  if (visual.kind === "compass") {
    const directions = ["up", "right", "down", "left"];
    const direction = directions[visual.orientation_degrees / 90];
    const angle = (visual.orientation_degrees - 90) * Math.PI / 180;
    const endX = 110 + Math.cos(angle) * 62, endY = 110 + Math.sin(angle) * 62;
    return <svg className="vr-svg" viewBox="0 0 220 220" role="img"
      aria-label={`${visual.label}: arrow facing ${direction}, ${visual.orientation_degrees} degrees clockwise from up`}>
      <defs><marker id={marker} markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#0f766e"/></marker></defs>
      <circle cx="110" cy="110" r="82" fill="#fff" stroke="#64748b" strokeWidth="2"/>
      <text x="110" y="21" textAnchor="middle" fill="#334155">N</text><text x="199" y="114" textAnchor="middle" fill="#334155">E</text>
      <text x="110" y="208" textAnchor="middle" fill="#334155">S</text><text x="21" y="114" textAnchor="middle" fill="#334155">W</text>
      <line x1="110" y1="110" x2={endX} y2={endY} stroke="#0f766e" strokeWidth="5" strokeLinecap="round" markerEnd={`url(#${marker})`}/>
      <circle cx="110" cy="110" r="5" fill="#334155"/>
    </svg>;
  }
  if (visual.kind === "analytical_growth") {
    const colors=["#047857","#4f46e5","#c2410c","#7e22ce"];
    const maxN=Math.max(1,...visual.series.flatMap(series=>series.points.map(point=>point.n)));
    const maxValue=Math.max(1,...visual.series.flatMap(series=>series.points.map(point=>point.value)));
    const x=(n:number)=>38+(n/maxN)*286;
    const y=(value:number)=>168-(value/maxValue)*112;
    const summary=visual.series.map(series=>{
      const point=series.points.find(item=>item.n===visual.focus);
      return `${series.name}: ${point?.value??"not modeled"} at n=${visual.focus}`;
    }).join("; ");
    return <div className="w-full min-w-0" data-visual-kind="analytical-growth">
      <svg className="vr-svg" viewBox="0 0 360 210" role="img" aria-label={`${visual.label}. ${visual.unit}. ${summary}`}>
        <path d="M38 56 V168 H328" fill="none" stroke="#94a3b8" strokeWidth="1.5"/>
        <text x="8" y="58" fill="#475569" fontSize="10">{maxValue}</text>
        <text x="25" y="171" fill="#475569" fontSize="10">0</text>
        <text x="38" y="190" fill="#475569" fontSize="10">0</text>
        <text x="314" y="190" fill="#475569" fontSize="10">{maxN}</text>
        <text x="180" y="207" textAnchor="middle" fill="#475569" fontSize="10">Input size n · {visual.unit}</text>
        {visual.series.map((series,index)=>{
          const ordered=series.points.slice().sort((a,b)=>a.n-b.n);
          const color=colors[index%colors.length];
          const d=ordered.map((point,pointIndex)=>`${pointIndex===0?"M":"L"} ${x(point.n)} ${y(point.value)}`).join(" ");
          const focused=ordered.find(point=>point.n===visual.focus);
          return <g key={series.name}>
            <path d={d} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
            {focused&&<circle cx={x(focused.n)} cy={y(focused.value)} r="4.5" fill={color} stroke="#fff" strokeWidth="2"/>}
            <text x="46" y={64+index*15} fill={color} fontSize="10">{series.name}: {series.formula}</text>
          </g>;
        })}
      </svg>
      <p className="mt-1 text-xs font-medium text-slate-600">Analytical model · not measured time</p>
    </div>;
  }
  if (visual.kind === "proportion_bar") return <div className="vr-proportion" role="img"
    aria-label={`${visual.label}: ${visual.percent}% of ${visual.base}`}>
    <div className="vr-proportion-label"><span>{visual.label}</span><strong>{visual.percent}%</strong></div>
    <div className="vr-proportion-track" aria-hidden="true"><span className="vr-proportion-fill" style={{width:`${visual.percent}%`}}/></div>
    <p>Whole amount <strong>{visual.base}</strong></p>
  </div>;
  if (visual.kind === "number_line") {
    const x=(value:number)=>30+(value-visual.min)/(visual.max-visual.min)*300;
    return <svg className="vr-svg vr-number-line" viewBox="0 0 360 118" role="img"
      aria-label={`${visual.label}: ${visual.points.map(point=>`${point.label} at ${point.value}`).join(", ")}`}>
      <text x="30" y="18" fill="#334155">{visual.label}</text>
      <path d="M30 70 H330 M30 65 V75 M330 65 V75" stroke="#64748b" strokeWidth="2"/>
      <text x="30" y="98" textAnchor="middle" fill="#334155">{visual.min}</text>
      <text x="330" y="98" textAnchor="middle" fill="#334155">{visual.max}</text>
      {visual.points.map((point,index)=>{
        const position=x(point.value), above=index%2===0, color=point.status==="focus"?"#0f766e":point.status==="comparison"?"#b45309":"#334155";
        return <g key={point.label} data-status={point.status??"given"}>
          <path d={`M${position} 63 V77`} stroke={color} strokeWidth="2"/>
          <circle cx={position} cy="70" r="5" fill={color}/>
          <text x={position} y={above?48:112} textAnchor="middle" fill={color}>{point.label}</text>
        </g>;
      })}
    </svg>;
  }
  return <svg className="vr-svg" viewBox="0 0 220 220" role="img" aria-label={`Clock hands at ${visual.hour} and ${visual.minute} degrees`}>
    <circle cx="110" cy="110" r="96" fill="#fff" stroke="#64748b" strokeWidth="2"/>
    {Array.from({length:12},(_,i)=><text key={i} x={110+78*Math.sin(i*Math.PI/6)} y={110-78*Math.cos(i*Math.PI/6)} textAnchor="middle" dominantBaseline="central" fill="#334155">{i||12}</text>)}
    <path d="M110 110 V58" stroke="#334155" strokeWidth="5" strokeLinecap="round" transform={`rotate(${visual.hour} 110 110)`}/>
    <path d="M110 110 V35" stroke="#0f766e" strokeWidth="3" strokeLinecap="round" transform={`rotate(${visual.minute} 110 110)`}/>
    <circle cx="110" cy="110" r="4" fill="#0f766e"/>
  </svg>;
}

type Props={frames:PracticeFrame[];title:string;source?:string;extra?:(PracticeFrame[]|null)[];extraLabels?:string[]};
type ReplayGroup={id:string;label:string;frames:PracticeFrame[]};

/** Group IDs are original hint slots, not positions in the filtered tab list. */
export default function VisualReplay({frames,title,source,extra=[],extraLabels=[]}:Props) {
  const [selected,setSelected]=useState("problem");
  const [speed,setSpeed]=useState(DEFAULT_SCENE_SPEED);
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
    <ReplayPlayer key={sequenceKey} frames={active.frames} source={source} speed={speed} setSpeed={setSpeed}/>
  </section>;
}

function ReplayPlayer({frames:active,source,speed,setSpeed}:{frames:PracticeFrame[];source?:string;speed:number;setSpeed:(value:number)=>void}) {
  const workspaceId=useId().replace(/:/g,"");
  const [mobileView,setMobileView]=useState<"state"|"source">("state");
  function moveMobileView(event:KeyboardEvent<HTMLButtonElement>,current:"state"|"source"){
    const next=event.key==="Home"?"state":event.key==="End"?"source":event.key==="ArrowRight"?(current==="state"?"source":"state"):event.key==="ArrowLeft"?(current==="source"?"state":"source"):undefined;
    if(!next||!source)return;
    event.preventDefault();setMobileView(next);document.getElementById(workspaceId+"-"+next+"-tab")?.focus();
  }
  const {index,playing,seek,toggle}=useScenePlayback(active.length,speed);
  const frame=active[index], previous=active[index-1];
  const changed=previous ? [
    ...frame.cells.flatMap(cell=>{
      const before=previous.cells.find(item=>item.label===cell.label);
      if(!before)return [`${cell.label}: added ${cell.value}`];
      return before.value!==cell.value ? [`${cell.label}: ${before.value} → ${cell.value}`] : [];
    }),
    ...previous.cells.filter(cell=>!frame.cells.some(item=>item.label===cell.label)).map(cell=>`${cell.label}: removed ${cell.value}`),
  ] : [];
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
      <span>{changed.length ? `Changed · ${changed.join("; ")}` : index===0 ? "Starting state" : "No value changed in this step"}</span>
    </p>}
    {source&&<div className="vr-mobile-tabs" role="tablist" aria-label="Notebook view">
      <button type="button" id={workspaceId+"-state-tab"} role="tab" tabIndex={mobileView==="state"?0:-1} aria-selected={mobileView==="state"} aria-controls={workspaceId+"-state"} onKeyDown={event=>moveMobileView(event,"state")} onClick={()=>setMobileView("state")}>State</button>
      <button type="button" id={workspaceId+"-source-tab"} role="tab" tabIndex={mobileView==="source"?0:-1} aria-selected={mobileView==="source"} aria-controls={workspaceId+"-source"} onKeyDown={event=>moveMobileView(event,"source")} onClick={()=>setMobileView("source")}>Source</button>
    </div>}
    <div className={source?"vr-workspace vr-workspace-code":"vr-workspace"} data-mobile-view={mobileView}>
    {source&&<pre id={workspaceId+"-source"} role="tabpanel" aria-labelledby={workspaceId+"-source-tab"} className="vr-source" aria-label="Authored source with current line highlighted"><code>{source.split("\n").map((line,i)=><span key={i} data-active={frame.source_line===i+1}><b>{i+1}</b>{line||" "}</span>)}</code></pre>}
    <div id={workspaceId+"-state"} role={source?"tabpanel":undefined} aria-labelledby={source?workspaceId+"-state-tab":undefined} key={index} className="vr-canvas" data-layout={frame.layout}>
      {frame.visual&&<Graphic visual={frame.visual}/>}
      {frame.visuals?.map((visual,visualIndex)=><Graphic key={visualIndex} visual={visual}/>)}
      <div className="vr-cells">
        {frame.cells.map((c,i)=><div key={c.label} className="vr-cell" data-active={c.active===true} data-changed={!!previous&&!previous.cells.some(p=>p.label===c.label&&p.value===c.value)}>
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
      <label>Speed <select value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{SCENE_SPEEDS.map(n=><option key={n} value={n}>{n}×</option>)}</select></label>
      <span aria-live={playing?"off":"polite"}>{index+1} / {active.length}</span>
      <input aria-label="Jump to illustration step" type="range" min={0} max={active.length-1} value={index} onChange={e=>seek(Number(e.target.value))}/>
    </nav>}
    <p className="vr-keyboard-help">Focus the replay to use ← / → to step, Home / End to seek, and Space to play or pause.</p>
  </div>;
}
