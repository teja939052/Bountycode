import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix,type Point} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const networkPolicyIds=Object.freeze(["cn-route-specific","cn-route-default",...["next-hop","dns-mx","dns-ttl","dns-recursive","dns-authoritative","dhcp-discover","tls-certificate","tls-symmetric","tls-integrity","tls-forward"].map(n=>"cn-protocol-"+n)]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
const blue="#2563eb",purple="#7c3aed",teal="#0891b2",amber="#b45309";
export default function NetworkPolicyScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,f=after.title==="Result"?before:after,kind=id.replace(/^cn-protocol-|^cn-route-/,""),w=width-32;
 let height=245,picture:import("react").ReactNode;
 const node=(at:Point,label:string,detail:string,color=blue)=><g transform={"translate("+at.x+" "+at.y+")"}><rect x="-43" y="-27" width="86" height="54" rx="9" fill="white" stroke={color} strokeWidth="1.5"/><rect x="-24" y="-18" width="48" height="18" rx="4" fill="#e2e8f0"/><path d="M-17 -11 H17 M-17 -6 H17" stroke={color} strokeWidth="1.5"/><circle cy="13" r="3" fill={color}/><text y="42" textAnchor="middle" fill="#334155" fontSize="11" fontWeight="750">{label}</text><text y="56" textAnchor="middle" fill="#475569" fontSize="10">{short(detail,17)}</text><title>{label+": "+detail}</title></g>;
 const line=(a:Point,b:Point,dash=false)=><path d={"M"+a.x+" "+a.y+" L"+b.x+" "+b.y} stroke="#94a3b8" strokeWidth="2" strokeDasharray={dash?"4 4":undefined} fill="none"/>;
 const packet=(a:Point,b:Point,t:number,label:string,color=teal)=>{const at=mix(a,b,clamp01(t));return <g transform={"translate("+at.x+" "+(at.y-11)+")"}><rect x="-23" y="-10" width="46" height="20" rx="5" fill={color}/><text y="4" textAnchor="middle" fill="white" fontSize="9" fontWeight="750">{short(label,7)}</text></g>};
 const output=(value:string,y:number)=> <g><rect x="16" y={y} width={w} height="38" rx="8" fill="#f8fafc" stroke="#cbd5e1"/><text x="24" y={y+24} fontSize="12" fontWeight="750" fill="#334155">{short(value,Math.floor((w-12)/6))}</text><title>{value}</title></g>;
 if(id.startsWith("cn-route-")||kind==="next-hop"){
  const routes=initial.cells.filter(c=>c.label.startsWith("R-")),destination=id.startsWith("cn-route-")?"192.0.2."+v.host:read(initial,"IP")??"",selected=cur.output??read(cur,"Next hop"),base=91;
  height=routes.length?base+routes.length*44+60:245;
  picture=routes.length?<><rect x="16" y="48" width={w} height="31" rx="7" fill="#eff6ff" stroke={blue}/><text x="25" y="68" fontSize="12" fill="#1d4ed8" fontWeight="750">Destination · {destination}</text>{routes.map((r,i)=><g key={r.label} transform={"translate(16 "+(base+i*44)+")"}><rect width={w} height="36" rx="7" fill={selected===r.label?"#cffafe":"white"} stroke={selected===r.label?teal:"#cbd5e1"}/><text x="9" y="14" fill="#475569" fontSize="10">{r.label}</text><text x="9" y="28" fill="#0f172a" fontSize="12" fontWeight="700">{r.value}</text>{selected===r.label&&<circle cx={w-17} cy="18" r="6" fill={teal}/>}</g>)}{output(selected?"Forward via "+selected:"Compare matching prefixes",height-47)}</>:<>{node({x:60,y:94},"IP destination",destination)}{node({x:width-60,y:94},"Next hop",selected??"not selected",purple)}{line({x:103,y:94},{x:width-103,y:94})}{after.title==="Forward"&&packet({x:103,y:94},{x:width-103,y:94},p,"IP")}{output(selected??"Select route for destination",188)}</>;
 }else if(kind==="dns-ttl"){
  const a=Number(read(before,"Remaining")??v.ttl),b=Number(read(f,"Remaining")??a),current=a+(b-a)*p;
  picture=<><text x="16" y="52" fontSize="12" fill="#475569">Cached DNS record · original TTL {v.ttl}s</text><rect x="16" y="79" width={w} height="40" rx="8" fill="#e2e8f0"/><rect width={w} height="40" rx="8" fill={current>0?teal:"#c2410c"} transform={"translate(16 79) scale("+clamp01(current/v.ttl)+" 1)"}/><text x={width/2} y="104" textAnchor="middle" fontSize="15" fill="#0f172a" fontWeight="750">{Number(current.toFixed(1))}s</text><text x="16" y="151" fontSize="12" fill="#475569">Elapsed: {v.elapsed}s</text>{output(cur.output??read(cur,"Action")??"Cache entry stored",188)}</>;
 }else if(kind==="dns-mx"){
  const selected=cur.output??read(cur,"Target"),values=[v.a,v.b],mx=Math.max(1,...values),cw=(w-12)/2;
  picture=<>{["A","B"].map((name,i)=><g key={name} transform={"translate("+(16+i*(cw+12))+" 65)"}><rect width={cw} height="97" rx="9" fill={selected===name||selected==="either"?"#cffafe":"#f8fafc"} stroke={selected===name?teal:"#cbd5e1"}/><text x={cw/2} y="18" textAnchor="middle" fill="#334155" fontSize="12" fontWeight="700">MX {name}</text><rect x="9" y="34" width={cw-18} height="15" rx="5" fill="#e2e8f0"/><rect width={cw-18} height="15" rx="5" fill={i?purple:blue} transform={"translate(9 34) scale("+values[i]/mx+" 1)"}/><text x={cw/2} y="69" textAnchor="middle" fontSize="12" fill="#475569">Preference {values[i]}</text><text x={cw/2} y="86" textAnchor="middle" fontSize="10" fill={!i&&!v.option?amber:"#047857"}>{!i&&!v.option?"Unavailable":"Usable"}</text></g>)}{output(selected?"Selected: "+selected:"Lower usable preference wins",188)}</>;
 }else if(kind==="dns-recursive"||kind==="dhcp-discover"||kind==="dns-authoritative"){
  const client={x:57,y:87},server={x:width-57,y:87};
  if(kind==="dns-recursive"){
   const upstream=[{x:58,y:195},{x:width/2,y:195},{x:width-58,y:195}],resolve=after.title==="Resolve",count=Number(read(cur,"Upstream queries")??0);height=328;
   picture=<>{line(client,server)}{node(client,"Client","app.example.test")}{node(server,"Resolver",v.option?"cache hit":"cache miss",purple)}{upstream.map((n,i)=><g key={i}>{line(server,n,true)}{node(n,["Root","TLD","Authority"][i],"DNS",teal)}{resolve&&!v.option&&p>i/3&&p<(i+1)/3&&packet(server,n,p*3-i,"query")}</g>)}{output(cur.output!==undefined?"Upstream queries: "+cur.output:cur.title==="Resolve"?"Upstream queries: "+count:"Client asks resolver",276)}</>;
  }else if(kind==="dhcp-discover"){
   const other={x:width-57,y:176},broadcast=after.title==="DISCOVER";height=286;
   picture=<>{line(client,server)}{line(client,other)}{node(client,"Client","unconfigured")}{node(server,"Server A","DHCP",purple)}{node(other,"Server B","DHCP",purple)}{broadcast&&<>{packet(client,server,p,"DISC")}{packet(client,other,p,"DISC")}</>}{output(cur.output!==undefined?"Responding servers: "+cur.output:read(cur,"Servers")??"No assigned address",238)}</>;
  }else{
   const answer=cur.output??read(cur,"Authoritative");
   picture=<>{line(client,server)}{node(client,"Question","DNS query")}{node(server,"Authority","example.test",purple)}{after.title==="Question"&&packet(client,server,p,"query")}{output(answer??"Check whether question is in zone",188)}</>;
  }
 }else{
  const certificate=kind==="tls-certificate",symmetric=kind==="tls-symmetric",integrity=kind==="tls-integrity",client={x:57,y:89},server={x:width-57,y:89},result=cur.output??read(cur,"Verification")??read(cur,"Proceed");
  const conditions=certificate?[["Trust",v.option],["Time",v.time],["Hostname",v.host]]:kind==="tls-forward"?[["Ephemeral",v.option],["Secrets safe",!v.secret]]:[];
  const h=conditions.length?320:245;height=h;
  picture=<>{line(client,server)}{node(client,"Client","TLS endpoint")}{node(server,"Server","TLS endpoint",purple)}
  {symmetric&&after.title==="Records"&&v.option===1&&packet(client,server,p,"record",purple)}
  {integrity&&after.title==="Verify"&&packet(client,server,p,v.option?"altered":"record",v.option?amber:teal)}
  {conditions.map(([name,value],i)=><g key={String(name)} transform={"translate(16 "+(172+i*29)+")"}><rect width={w} height="24" rx="6" fill={value?"#ecfdf5":"#fff7ed"} stroke="#cbd5e1"/><text x="8" y="16" fontSize="11" fill="#475569">{name}</text><text x={w-8} y="16" fontSize="11" textAnchor="end" fill={value?"#047857":amber} fontWeight="750">{value?"pass":"fail"}</text></g>)}
  {output(result??(symmetric?read(cur,"Keys")??"Handshake":cur.title),h-46)}</>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" data-primitive="network-policy" aria-label="Network policy and protocol decisions"><text x="16" y="24" fill="#1d4ed8" fontSize="12" fontWeight="750">{kind.toUpperCase().replaceAll("-"," ")}</text>{picture}</svg><p className="bc-vp-help">Conceptual protocol and policy model. No packets are actually transmitted, and cryptography is not implemented here.</p></div>
}
