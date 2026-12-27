import {ribbonOffset,tokenizeLine,type CodeState} from "./focusModel";
import "./visualPrimitives.css";
export type CodeSyncRibbonProps={lines:readonly string[];language:string;before:CodeState;after:CodeState;phase:number;committed:boolean};
/** Line geometry is local to the scroll container; no viewport offsets or independent tween. */
export default function CodeSyncRibbon({lines,language,before,after,phase,committed}:CodeSyncRibbonProps){
 const current=committed?after:before,valid=lines.length>0&&before.activeLine>=1&&before.activeLine<=lines.length&&after.activeLine>=1&&after.activeLine<=lines.length;
 return <section className="bc-vp-code" aria-label="Synchronized source code" data-primitive="code-sync-ribbon">
 <header className="bc-vp-code-head"><span>{language.toUpperCase()} · SOURCE TRACE</span><span>{valid?"Line "+current.activeLine:"No active line"}</span></header>
 <div className="bc-vp-code-scroll"><div className="bc-vp-code-body">
 {valid&&<div aria-hidden="true" className="bc-vp-code-ribbon" data-tone={current.tone??"normal"} style={{transform:"translateY("+ribbonOffset(before.activeLine,after.activeLine,phase)+"px)"}}/>}
 {lines.map((line,i)=><div key={i} className="bc-vp-code-line" aria-current={valid&&i+1===current.activeLine?"step":undefined}><span className="bc-vp-code-number">{String(i+1).padStart(2,"0")}</span><code>{tokenizeLine(line,language).map((token,k)=><span key={k} className="bc-vp-code-token" data-kind={token.kind}>{token.text}</span>)}</code></div>)}
 </div></div>
 <div className="bc-vp-code-badges" aria-label="Active line variables">{Object.entries(current.badges??{}).map(([name,value])=><span key={name}>{name} = {value}</span>)}</div>
 </section>
}
