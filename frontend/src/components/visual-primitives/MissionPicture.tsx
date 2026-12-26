import type {CSSProperties} from "react";
import type {Frame} from "../learning/foundation-labs/contracts";
import {themeFor,missionEntities,entryMotion,mutationMotion} from "../learning/foundation-labs/missionPictureModel";
import {layoutCells,phaseBetween,springProgress,clamp01,center,type CellBox} from "./geometry";
import MemoryCell from "./MemoryCell";
import PointerCursor from "./PointerCursor";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
import "./missionPicture.css";
type Props={domain:string;before:Frame;after:Frame;phase:number};
const shorten=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
/** Only authored state is drawn. No fictional data transfer, join edges or packet route inferred from labels. */
export default function MissionPicture({domain,before,after,phase}:Props){
 const {ref,width}=useStageWidth(),theme=themeFor(domain),entities=missionEntities(before,after,phase),committed=phase>=.85;
 const track=theme.shape==="track",rows=theme.shape==="rows",objects=theme.shape==="objects",protocol=theme.shape==="protocol";
 const grid=layoutCells(entities.map(c=>({id:c.id})),width,75);
 const rowHeight=58,rowGap=10,pad=16;
 const boxes:CellBox[]=track||objects?grid.boxes:entities.map((c,i)=>({id:c.id,x:pad,y:66+i*(rowHeight+rowGap),width:width-pad*2,height:rowHeight}));
 const height=Math.max(140,...boxes.map(b=>b.y+b.height+20));
 const oldActive=before.cells.find(c=>c.active||c.status==="active"||c.status==="match"),newActive=after.cells.find(c=>c.active||c.status==="active"||c.status==="match");
 const pointerA=boxes.find(b=>entities.find(c=>c.id===b.id)?.label===oldActive?.label),pointerB=boxes.find(b=>entities.find(c=>c.id===b.id)?.label===newActive?.label);
 const p=clamp01(springProgress(phaseBetween(phase,.05,.85)));
 const selected=entities.find(c=>c.active&&!c.departing),headline=committed?after.title:before.title;
 return <div ref={ref} className="bc-vp-root bc-mission-picture" style={{"--mission-accent":theme.accent,"--mission-surface":theme.surface} as CSSProperties}>
 <svg viewBox={"0 0 "+width+" "+height} role="img" aria-label={theme.name+": "+headline}>
 <rect x="0" y="0" width={width} height="44" rx="12" fill={theme.surface}/>
 <circle cx="19" cy="22" r="5" fill={theme.accent}/><text x="32" y="26" fill={theme.accent} fontSize="11" fontWeight="750">{theme.label}</text>
 <text x={width-14} y="26" textAnchor="end" fontSize="11" fill="#475569">{entities.length} visible state {entities.length===1?"item":"items"}</text>
 {entities.map((entity,i)=>{const b=boxes[i];if(!b)return null;const moving=entity.entering&&committed?entryMotion(phase,i):{dy:0,opacity:1,scale:1},pulse=entity.changed&&committed?mutationMotion(phase).scale:1;
  const active=entity.active&&committed||entity.changed&&committed,ink="#0f172a";
  if(track)return <g key={entity.id} transform={"translate(0 "+moving.dy+")"} opacity={moving.opacity}><MemoryCell box={b} label={entity.label} value={entity.value} active={active} visited={entity.checked} commitProgress={phaseBetween(phase,.85,1)}/></g>;
  if(objects)return <g key={entity.id} transform={"translate("+b.x+" "+(b.y+moving.dy)+")"} opacity={moving.opacity}><rect width={b.width} height={b.height} rx="13" fill="white" stroke={active?theme.accent:"#cbd5e1"} strokeWidth={active?2:1}/><rect width={b.width} height="28" rx="12" fill={theme.surface}/><text x={b.width/2} y="19" fontSize="11" textAnchor="middle" fontWeight="700" fill={theme.accent}>{shorten(entity.label,18)}</text><text x={b.width/2} y="58" fontWeight="750" fontSize="15" fill={ink} textAnchor="middle">{shorten(entity.value,16)}</text><title>{entity.label+": "+entity.value}</title></g>;
  const split=rows?b.width*.46:protocol?b.width*.40:b.width*.45;
  return <g key={entity.id} transform={"translate("+b.x+" "+(b.y+moving.dy)+")"} opacity={moving.opacity}>
   <title>{entity.label+": "+entity.value}</title><rect width={b.width} height={b.height} rx="10" fill={active?theme.surface:"white"} stroke={active?theme.accent:"#cbd5e1"} strokeWidth={active?2:1}/>
   {rows?<><path d={"M"+split+" 0 V"+b.height} stroke="#e2e8f0"/><rect x="1" y="1" width={split-1} height={b.height-2} rx="9" fill={theme.surface}/></>:<><rect x="0" y="0" width="4" height={b.height} rx="2" fill={active?theme.accent:"#cbd5e1"}/><circle cx="17" cy={b.height/2} r="4" fill={active?theme.accent:"#94a3b8"}/></>}
   <text x={rows?12:28} y={b.height/2+4} fontSize="12" fill="#475569" fontWeight="650">{shorten(entity.label,Math.max(8,Math.floor(split/7)-2))}</text>
   <g transform={"translate("+(split+12)+" "+(b.height/2)+") scale("+pulse+")"}><text y="5" fill={ink} fontSize="15" fontWeight="750" fontFamily="ui-monospace,monospace">{shorten(entity.value,Math.max(7,Math.floor((b.width-split-20)/8)))}</text></g>
   {entity.changed&&committed&&<rect x="2" y="2" width={b.width-4} height={b.height-4} rx="9" fill="none" stroke={theme.accent} strokeWidth="2" opacity={1-phaseBetween(phase,.85,1)}/>}
  </g>;
 })}
 {track&&pointerA&&pointerB&&<PointerCursor from={{x:center(pointerA).x,y:pointerA.y-2}} to={{x:center(pointerB).x,y:pointerB.y-2}} phase={p} label="focus" tone={domain==="dsa"?"violet":"blue"}/>}
 {!entities.length&&<text x={width/2} y="95" textAnchor="middle" fontSize="13" fill="#475569">No visible state items in this step.</text>}
 </svg><p className="bc-vp-help">{selected?"Highlighted: "+selected.label+". ":""}The picture reflects the current trace. Full values remain in the state watchers below.</p></div>
}
