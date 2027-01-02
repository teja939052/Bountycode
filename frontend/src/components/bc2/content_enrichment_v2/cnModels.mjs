// Bounded network teaching traces; no live network requests or packet capture.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function networkLayer(input){
 const layer=choice(input.layer,["physical","link","network","transport"]),medium=choice(input.medium,["fiber","copper","radio"]);
 const unit={physical:"bits",link:"frame",network:"packet",transport:"segment"}[layer];
 const detail={physical:`Encoded bits are carried as ${medium==="fiber"?"optical pulses":medium==="copper"?"electrical signals":"radio signals"}.`,link:"A local Ethernet link carries frames identified by link-layer addresses.",network:"IP routers forward packets between networks.",transport:"In this TCP example ports identify transport endpoints."}[layer];
 return {frames:[step("Inspect the delivery scope",detail,{Layer:layer,Medium:medium}),step("Identify the data unit","The selected abstraction handles this unit in the example.",{Unit:unit})],result:unit};
}
function tcpHandshake(input){
 const received=whole(input.received,0,3),states=["closed","syn sent","syn acknowledged","established"],packets=["SYN","SYN-ACK","ACK"];
 const frames=[step("Start client/server handshake","This example assumes all delivered handshake packets are valid and no retransmission occurs.",{State:"closed"})];
 for(let i=0;i<received;i++)frames.push(step("Deliver "+packets[i],"Advance the modeled exchange in order.",{Packet:packets[i],State:states[i+1]}));
 return {frames,result:states[received]};
}
function byteAck(input){
 const start=whole(input.start,0,100000),length=whole(input.length,1,10000),gap=choice(input.gap,["yes","no"]);
 const ack=gap==="yes"?start:start+length;
 return {frames:[step("Read next expected byte","TCP cumulative ACK identifies the next contiguous byte expected.",{Expected:start,Length:length}),step("Process segment",gap==="yes"?"The received data is beyond a gap; cumulative ACK stays at the missing byte.":"Contiguous received bytes advance the ACK.",{ACK:ack})],result:ack};
}
function retransmit(input){
 const delivered=choice(input.delivered,["yes","no"]),acked=choice(input.acked,["yes","no"]);
 if(delivered==="no"&&acked==="yes")throw Error("This fixture cannot acknowledge a segment that never arrived.");
 const attempts=acked==="yes"?1:2;
 return {frames:[step("Send a TCP segment","A timeout can occur when the expected acknowledgment is not received, even if the segment itself arrived.",{Delivered:delivered,ACK:acked}),step("Check timeout","This simplified example performs one retransmission if the acknowledgment is absent.",{Transmissions:attempts})],result:attempts};
}
function halfClose(input){
 const side=choice(input.side,["client","server"]),origin=choice(input.origin,["client","server"]);
 return {frames:[step("Send FIN in one direction","Sending FIN ends data transmission in that direction; TCP is full duplex.",{FIN:side}),step("Inspect next application send","The other direction can continue sending until it also closes.",{Sender:origin,Decision:side===origin?"blocked":"allowed"})],result:side===origin?"blocked":"allowed"};
}
function receiveWindow(input){
 const capacity=whole(input.capacity,1,10000),buffered=whole(input.buffered,0,capacity),read=whole(input.read,0,buffered);
 return {frames:[step("Inspect receive buffer","In this simplified flow-control example the advertised receive window is free buffer space.",{Capacity:capacity,Buffered:buffered}),step("Application reads bytes","Reading frees buffer space.",{Read:read,"Advertised window":capacity-buffered+read})],result:capacity-buffered+read};
}
function congestionWindow(input){
 const window=whole(input.window,2,1000),loss=choice(input.loss,["yes","no"]);
 const next=loss==="yes"?Math.max(1,Math.floor(window/2)):window;
 return {frames:[step("Inspect congestion window","This example uses an illustrative multiplicative decrease of one half after detected loss; real TCP algorithms differ.",{Window:window,Loss:loss}),step("Adjust sending allowance","Congestion control concerns network conditions, distinct from receiver capacity.",{"Next congestion window":next})],result:next};
}
function udpDatagram(input){
 const sent=whole(input.sent,1,12),lost=whole(input.lost,0,sent);
 return {frames:[step("Send independent datagrams","UDP does not guarantee delivery, ordering, or automatic retransmission.",{Sent:sent,Lost:lost}),step("Inspect delivered datagrams","The fixture assumes no application retry or duplication.",{Delivered:sent-lost})],result:sent-lost};
}
function portDelivery(input){
 const port=whole(input.port,1,65535),protocol=choice(input.protocol,["tcp","udp"]);
 const listeners={"tcp:443":"https","udp:53":"dns","tcp:53":"dns"};
 const service=listeners[protocol+":"+port]??"no listener";
 return {frames:[step("Read transport destination","The fixture has TCP 443 and TCP/UDP 53 listeners; protocol and port both matter.",{Protocol:protocol,Port:port}),step("Demultiplex to a listener","Port alone is not a complete flow identifier; this models local listener selection.",{Service:service})],result:service};
}
function ipv4(raw){const p=String(raw).trim().split(".");if(p.length!==4||p.some(s=>!/^\d{1,3}$/.test(s)||Number(s)>255))throw Error("Use an IPv4 dotted-decimal address.");return p.reduce((n,s)=>n*256+Number(s),0);}
function ipText(n){return [24,16,8,0].map(s=>(n>>>s)&255).join(".")}
function ipBlock(ip,prefix){const size=2**(32-prefix);return {size,network:Math.floor(ip/size)*size,broadcast:Math.floor(ip/size)*size+size-1}}
function addressClass(input){
 const ip=ipv4(input.ip),a=ip>>>24,b=(ip>>>16)&255;
 const result=a===127?"loopback":a===169&&b===254?"link-local":a===10||a===172&&b>=16&&b<=31||a===192&&b===168?"private":"other";
 return {frames:[step("Inspect address scope","IPv4 private use, loopback and link-local are distinct special-use ranges.",{Address:ipText(ip)}),step("Classify the address","Link-local may be configured automatically if DHCP is unavailable; other special-use ranges are outside this bounded classification.",{Scope:result})],result};
}
function natFlow(input){
 const internal=ipv4(input.internal),external=ipv4(input.external),port=whole(input.port,1,65535),mapped=whole(input.mapped,1,65535);
 return {frames:[step("Read outgoing fixture flow","A source NAT/PAT device translates an internal source endpoint to an external endpoint.",{"Internal source":ipText(internal)+":"+port}),step("Record mapping for return traffic","The fixture supplies an allocated external port; real NAT maintains per-flow state.",{"Translated source":ipText(external)+":"+mapped,"Return destination":ipText(internal)+":"+port})],result:ipText(external)+":"+mapped};
}
function subnetMath(input){
 const ip=ipv4(input.ip),prefix=whole(input.prefix,0,32),mode=choice(input.mode,["bits","size","network","broadcast"]),block=ipBlock(ip,prefix);
 const value=mode==="bits"?32-prefix:mode==="size"?block.size:mode==="network"?ipText(block.network):prefix>=31?"not conventional":ipText(block.broadcast);
 return {frames:[step("Split the IPv4 address","A prefix fixes the leading bits; a block contains 2^hostBits addresses.",{IP:ipText(ip),Prefix:prefix,"Host bits":32-prefix}),step("Calculate block boundaries","The broadcast interpretation is for ordinary prefixes /0–/30; /31 and /32 do not use the traditional host/broadcast distinction.",{"Network":ipText(block.network),"Block size":block.size,"Last address":ipText(block.broadcast),Result:value})],result:value};
}
function routeLookup(input){
 const ip=ipv4(input.ip),raw=String(input.routes).trim().split(",");if(raw.length>12)throw Error("Use at most 12 routes.");
 const routes=raw.map(entry=>{const [cidr,hop,...extra]=entry.split(":");if(extra.length||!hop||!/^[A-Za-z0-9_-]{1,16}$/.test(hop))throw Error("Use IPv4/prefix:nextHop routes.");const [base,p,...rest]=cidr.split("/");if(rest.length||p===undefined)throw Error("Include a prefix.");const prefix=whole(p,0,32),network=ipv4(base);if(ipBlock(network,prefix).network!==network)throw Error("Route base must be the prefix network address.");return {prefix,network,hop}});
 const matching=routes.filter(r=>ipBlock(ip,r.prefix).network===r.network).sort((a,b)=>b.prefix-a.prefix),selected=matching[0];
 return {frames:[step("Find matching prefixes","A destination can match several routes, including the default /0.",{Destination:ipText(ip),Matches:matching.map(r=>ipText(r.network)+"/"+r.prefix).join(",")||"none"}),step("Choose longest prefix","The most specific matching prefix wins; ties use input order in this fixture (real route selection has additional policy).",{NextHop:selected?.hop??"no route"})],result:selected?.hop??"no route"};
}
function ttlHops(input){
 const ttl=whole(input.ttl,1,255),hops=whole(input.hops,0,300),remaining=Math.max(0,ttl-hops);
 return {frames:[step("Track packet lifetime","Each forwarding router decrements TTL by one in this bounded trace.",{TTL:ttl,Hops:hops}),step("Check expiration","If TTL reaches zero the router discards the packet, limiting routing loops.",{Remaining:remaining,Outcome:remaining?"forwarded":"expired"})],result:remaining};
}
function localNextHop(input){
 const local=ipv4(input.local),destination=ipv4(input.destination),prefix=whole(input.prefix,0,32),gateway=ipv4(input.gateway);
 const same=ipBlock(local,prefix).network===ipBlock(destination,prefix).network;
 return {frames:[step("Compare subnet prefixes","The fixture uses one connected subnet and one gateway for remote destinations.",{Local:ipText(local),Destination:ipText(destination),Prefix:prefix}),step("Resolve local link target",same?"Resolve the destination IP to its link-layer address.":"Resolve the gateway IP to its link-layer address; the end-to-end IP destination remains remote.",{"Link target IP":ipText(same?destination:gateway)})],result:ipText(same?destination:gateway)};
}
function switchForward(input){
 const mode=choice(input.mode,["learn","flood","vlan"]),incoming=whole(input.incoming,1,8),ports=String(input.ports).trim().split(",").map(v=>whole(v,1,8));
 if(!ports.includes(incoming)||new Set(ports).size!==ports.length)throw Error("Use distinct eligible ports including the incoming port.");
 if(mode==="learn")return {frames:[step("Receive a frame","Learn the source MAC location from the ingress port.",{"Source MAC":"A",Ingress:incoming}),step("Update forwarding table","The source mapping is refreshed.",{"A → port":incoming})],result:incoming};
 const forwarded=ports.filter(p=>p!==incoming);
 return {frames:[step("Identify eligible egress ports",mode==="vlan"?"The fixture includes only ports in the incoming VLAN. Other VLANs are isolated.":"The unknown destination is absent from the forwarding table.",{Ingress:incoming,Eligible:ports.join(",")}),step("Flood except ingress","Send copies to the eligible forwarding ports other than the ingress.",{Ports:forwarded.join(",")||"none"})],result:forwarded.length};
}
function bridgeLoop(input){
 const redundant=choice(input.redundant,["forwarding","blocked"]);
 return {frames:[step("Inspect a triangle of bridges","With all three links forwarding there is a layer-two cycle.",{RedundantLink:redundant}),step("Apply the tree state","A nonforwarding redundant link breaks the forwarding cycle in this fixture.",{Cycle:redundant==="blocked"?"no":"yes"})],result:redundant==="blocked"?"no cycle":"cycle"};
}
export const cnModels={networkLayer,tcpHandshake,byteAck,retransmit,halfClose,receiveWindow,congestionWindow,udpDatagram,portDelivery,addressClass,natFlow,subnetMath,routeLookup,ttlHops,localNextHop,switchForward,bridgeLoop};
