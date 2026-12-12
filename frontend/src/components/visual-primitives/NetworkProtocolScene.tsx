import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix,type Point} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
export const networkSceneIds=Object.freeze([
 ...["handshake","ack","retransmit","half-close","receive-window"].map(x=>"cn-tcp-"+x),
 ...["prefix","size","network","broadcast"].map(x=>"cn-cidr-"+x),
 ...["mac-learn","unknown-flood","vlan","spanning-tree","dns-a","dns-aaaa","dns-cname","dns-ptr","dhcp-offer","dhcp-request","dhcp-ack","http-get","http-put","http-post","http-patch","http-created","http-unauthenticated","http-forbidden","http-not-found"].map(x=>"cn-protocol-"+x)
]);
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const trim=(s:string,n=24)=>s.length>n?s.slice(0,n-1)+"…":s;
const blue="#2563eb",purple="#7c3aed",teal="#0891b2",amber="#d97706";
function Node({at,label,detail,color=blue}:{at:Point;label:string;detail?:string;color?:string}){
 return <g transform={"translate("+at.x+" "+at.y+")"}><rect x="-39" y="-27" width="78" height="54" rx="10" fill="white" stroke={color} strokeWidth="1.7"/><rect x="-23" y="-17" width="46" height="22" rx="4" fill="#e2e8f0"/><path d="M-17 -11 H17 M-17 -5 H17" stroke={color} strokeWidth="2"/><circle cx="0" cy="15" r="3" fill={color}/><text y="43" fontSize="11" textAnchor="middle" fill="#334155" fontWeight="700">{label}</text>{detail&&<text y="58" fontSize="10" textAnchor="middle" fill="#475569">{trim(detail,18)}</text>}</g>
}
function Link({a,b,muted=false}:{a:Point;b:Point;muted?:boolean}){return <path d={"M"+a.x+" "+a.y+" L"+b.x+" "+b.y} stroke={muted?"#cbd5e1":"#94a3b8"} strokeWidth="2" fill="none" strokeDasharray={muted?"4 6":undefined}/>}
function Packet({a,b,p,label,color=teal,opacity=1}:{a:Point;b:Point;p:number;label:string;color?:string;opacity?:number}){
 const at=mix(a,b,clamp01(p));return <g transform={"translate("+at.x+" "+at.y+")"} opacity={opacity}><rect x="-30" y="-13" width="60" height="26" rx="6" fill={color}/><path d="M-21 -6 H-12 M-21 0 H-12 M-21 6 H-12" stroke="white" strokeWidth="1.3"/><text x="7" y="4" fontSize="10" fontWeight="750" fill="white" textAnchor="middle">{trim(label,8)}</text><title>{label}</title></g>
}
function Result({width,y,value,label="OBSERVED RESULT",color="#334155"}:{width:number;y:number;value:string;label?:string;color?:string}){
 return <g><rect x="16" y={y} width={width-32} height="49" rx="9" fill="#f8fafc" stroke="#cbd5e1"/><text x="26" y={y+16} fontSize="10" fontWeight="700" fill="#64748b">{label}</text><text x="26" y={y+36} fontSize="13" fontWeight="750" fill={color}>{trim(value,Math.floor((width-52)/7))}</text><title>{value}</title></g>
}
export default function NetworkProtocolScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before;
 const suffix=id.replace(/^cn-protocol-|^cn-tcp-|^cn-cidr-|^cn-route-/,""),left={x:58,y:105},right={x:width-58,y:105},middle={x:width/2,y:105};
 let height=236,picture:import("react").ReactNode;
 if(id.startsWith("cn-cidr-")){
  const host=v.host??70,hostBits=32-v.prefix,netBits=8-hostBits,bits=host.toString(2).padStart(8,"0"),bw=(width-40)/8,changed=cur.title!=="Prefix",mask=suffix==="network"?"0":suffix==="broadcast"?"1":null;
  picture=<><text x="16" y="51" fontSize="12" fill="#334155">192.0.2 · /{v.prefix} · final octet</text>{bits.split("").map((bit,i)=>{const network=i<netBits,x=20+i*bw,masked=mask&&changed&&!network;return <g key={i}><rect x={x+1} y="73" width={bw-3} height="48" rx="5" fill={network?"#dbeafe":"#ffedd5"} stroke={network?blue:amber}/><text x={x+bw/2} y="104" textAnchor="middle" fontSize="19" fontWeight="750" fill={network?"#1d4ed8":"#92400e"}>{masked?mask:bit}</text></g>})}<text x="20" y="139" fontSize="11" fill={blue}>Blue: prefix bits</text><text x={width-20} y="139" textAnchor="end" fontSize="11" fill={amber}>Orange: host bits ({hostBits})</text><g opacity={changed?p:0}><rect x="20" y="151" width={width-40} height="10" rx="5" fill="#e2e8f0"/><rect x="20" y="151" width={width-40} height="10" rx="5" fill={teal} transform={"translate(20 0) scale("+p+" 1) translate(-20 0)"}/></g><Result width={width} y={177} value={cur.output??(changed?"Block size: "+(read(cur,"Block size")??"—"):"Inspect the prefix")} label="SUBNET CALCULATION"/></>;
 }else if(["unknown-flood","vlan","mac-learn","spanning-tree"].includes(suffix)){
  height=284;
  if(suffix==="spanning-tree"){
   const points=[{x:width/2,y:76},{x:64,y:181},{x:width-64,y:181}],edges=["AB","BC","CA"],active=(f:Frame)=>(read(f,"Active links")??read(initial,"Links")??"").split(","),selected=active(cur);
   picture=<>{edges.map((e,i)=>{const a=points[i],b=points[(i+1)%3],on=selected.includes(e);return <g key={e}><Link a={a} b={b} muted={!on}/><text x={(a.x+b.x)/2+5} y={(a.y+b.y)/2-5} fontSize="11" fill={on?teal:amber}>{on?e:"Blocked"}</text></g>})}{points.map((at,i)=><Node key={i} at={at} label={["A","B","C"][i]} color={purple}/>)}<Result width={width} y={232} value={cur.output??read(cur,"Cycle")??"Physical triangle"}/></>;
  }else{
   const source=v.ingress??v.source??v.port,portPoints=[{x:49,y:79},{x:width-49,y:79},{x:49,y:188},{x:width-49,y:188}],sw={x:width/2,y:133};
   const reached=(f:Frame)=>{const raw=f.output??read(f,"Reached ports");if(raw!==undefined)return raw.split(",").map(Number).filter(Number.isFinite);return f.cells.filter(c=>c.value==="send").map(c=>Number(c.label.split(" ").at(-1)))};
   const out=reached(after),currentReached=reached(cur),forwarding=suffix!=="mac-learn"&&out.length>0;
   picture=<>{portPoints.map((at,i)=><Link key={i} a={at} b={sw} muted={i+1!==source&&!currentReached.includes(i+1)}/>)}<Node at={sw} label="Switch" color={purple}/>{portPoints.map((at,i)=><Node key={i} at={at} label={"Port "+(i+1)} color={i+1===source?blue:currentReached.includes(i+1)?teal:"#94a3b8"}/>)}{source>=1&&source<=4&&<Packet a={portPoints[source-1]} b={sw} p={Math.min(1,p*2)} label="frame" opacity={p<.5?1:0}/>}
   {forwarding&&p>.5&&out.filter(i=>i>=1&&i<=4).map(i=><Packet key={i} a={sw} b={portPoints[i-1]} p={(p-.5)*2} label="frame"/>)}<Result width={width} y={234} value={cur.output??read(cur,"Reached ports")??read(cur,"MAC M")??"Inspect eligible ports"}/></>;
  }
 }else if(id.startsWith("cn-tcp-")||suffix.startsWith("http-")||suffix.startsWith("dhcp-")||suffix.startsWith("dns-")){
  const tcp=id.startsWith("cn-tcp-"),http=suffix.startsWith("http-"),dns=suffix.startsWith("dns-"),window=tcp&&suffix==="receive-window";
  const headline=after.title,terminal=headline==="Result",same=before.title===after.title;
  // Explicit protocol stages only. A summary frame never creates an extra packet.
  const response=tcp?(suffix==="handshake"?headline==="SYN-ACK":/ACK|acknowledge|Server still sends|Complete/.test(headline)&&headline!=="SYN"):http?headline==="Response":dns?/Answer|Resolve|Question/.test(headline):/OFFER|Response/.test(headline);
  const label=tcp?headline==="SYN-ACK"?"SYN-ACK":/ACK|acknowledge|Complete/.test(headline)?"ACK":/FIN/.test(headline)?"FIN":"DATA":http?headline==="Response"?"HTTP "+(read(after,"Status")??""):suffix.slice(5).toUpperCase():dns?"DNS":headline==="Response"?read(after,"Response")??"reply":headline;
  const drop=tcp&&suffix==="retransmit"&&headline==="Network"&&v.loss===1;
  const canMove=!same&&!terminal&&(!dns||/Query|Answer|Resolve|Question|PTR/.test(headline))&&(!window||headline==="Send new data");
  const routeP=drop?Math.min(p,.5):p;
  const from=response?right:left,to=response?left:right;
  const details=cur.cells.map(c=>c.label+": "+c.value).join(" · ");
  picture=<><Link a={left} b={right}/><Node at={left} label={dns?"Client":tcp?"Client":http?"Client":"DHCP client"}/><Node at={right} label={dns?"DNS service":http?"HTTP server":tcp?"Server":"DHCP server"} color={purple}/>
   {canMove&&<Packet a={from} b={to} p={routeP} label={label} color={drop?amber:teal} opacity={drop&&p>.7?0:1}/>}
   {drop&&done&&<text x={middle.x} y="74" textAnchor="middle" fontSize="12" fill="#c2410c" fontWeight="750">LOST</text>}
   {window&&<text x={middle.x} y="64" textAnchor="middle" fontSize="11" fill="#475569">Advertised {v.window} · outstanding {v.outstanding}</text>}
   <Result width={width} y={178} value={cur.output??details} label={cur.title.toUpperCase()}/></>;
 }else{
  const parts=cur.cells.filter(c=>c.label!=="Answer");
  picture=<><Node at={left} label={id.startsWith("cn-route-")||suffix==="next-hop"?"Destination":"Sender"}/><Node at={right} label={id.startsWith("cn-route-")||suffix==="next-hop"?"Next hop":"Receiver"} color={purple}/><Link a={left} b={right}/><g opacity={done?1:p}><rect x={middle.x-35} y="87" width="70" height="35" rx="8" fill="#fef3c7" stroke={amber}/><text x={middle.x} y="108" textAnchor="middle" fontSize="10" fill="#92400e" fontWeight="750">{id.includes("tls")?"CHECK":"ROUTE"}</text></g><Result width={width} y={178} label={cur.title.toUpperCase()} value={cur.output??parts.map(c=>c.label+": "+c.value).join(" · ")}/></>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Network protocol illustration" data-primitive="network-protocol"><text x="16" y="24" fontSize="12" fontWeight="750" fill="#1d4ed8">{suffix.toUpperCase().replaceAll("-"," ")}</text>{picture}</svg><p className="bc-vp-help">Conceptual teaching diagram, not captured traffic. Protocol values and decisions are taken from the current authored trace.</p></div>
}
