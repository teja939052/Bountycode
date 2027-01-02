// Bounded network teaching traces; no live network requests or packet capture.
function whole(v,min=0,max=1000){const n=Number(v);if(String(v).trim()===""||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use a whole number from ${min} to ${max}.`);return n;}
function choice(v,options){const s=String(v).trim().toLowerCase();if(!options.includes(s))throw Error("Choose "+options.join(" or ")+".");return s;}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value)}))});
function networkLayer(input){
 if(input.mode==="ipv6"){
  const raw=String(input.address??"").trim().toLowerCase();
  if(!raw||raw.includes(".")||raw.split("::").length>2||raw.includes(":::"))throw Error("Enter a valid IPv6 address using hexadecimal groups and at most one ::.");
  const compressed=raw.includes("::"),[leftRaw,rightRaw]=raw.split("::"),validGroups=text=>text?text.split(":"):[],left=validGroups(leftRaw),right=compressed?validGroups(rightRaw):[];
  const groups=[...left,...right];
  if(groups.some(group=>!/^[0-9a-f]{1,4}$/.test(group))||(compressed?groups.length>=8:groups.length!==8))throw Error("IPv6 needs eight 16-bit hexadecimal groups; :: may replace one or more zero groups.");
  const zeros=compressed?8-groups.length:0,expanded=[...left,...Array(zeros).fill("0"),...right].map(group=>parseInt(group||"0",16).toString(16));
  if(!compressed&&expanded.length!==8)throw Error("An uncompressed IPv6 address needs eight groups.");
  let bestStart=-1,bestLength=1;
  for(let i=0;i<expanded.length;){if(expanded[i]!=="0"){i++;continue;}let j=i;while(j<expanded.length&&expanded[j]==="0")j++;if(j-i>bestLength){bestStart=i;bestLength=j-i;}i=j;}
  const normalized=bestStart<0?expanded.join(":"):expanded.slice(0,bestStart).join(":")+"::"+expanded.slice(bestStart+bestLength).join(":");
  return {frames:[step("Read the IPv6 address","IPv6 has eight 16-bit groups for 128 total bits. Leading zeros in a group may be omitted.",{Input:raw,Groups:8,"Bits":128}),step("Expand and compress zero groups","A single :: replaces one consecutive run of one or more zero groups; the normalized fixture uses the longest run.",{Expanded:expanded.join(":"),Normalized:normalized,"Compressed groups":zeros})],result:128};
 }
 if(input.mode==="encapsulation"){
  const transport=choice(input.transport,["tcp","udp"]),payload=String(input.payload??"").trim(),source=String(input.source??"").trim(),destination=String(input.destination??"").trim(),sourcePort=whole(input.sourcePort,1,65535),destinationPort=whole(input.destinationPort,1,65535);
  if(!payload||payload.length>80)throw Error("Use 1–80 characters of illustrative application data.");
  ipv4(source);ipv4(destination);
  const transportUnit=transport==="tcp"?"segment":"datagram",frames=[
   step("Create application data","HTTP is an application-layer protocol in this example.",{Protocol:"HTTP",Data:payload}),
   step("Add transport information",transport==="tcp"?"TCP provides a byte stream; this is an illustrative segment, not a network transmission.":"UDP carries a datagram and does not provide TCP's ordered byte-stream service.",{Protocol:transport.toUpperCase(),"Source port":sourcePort,"Destination port":destinationPort,"Data unit":transportUnit}),
   step("Add IP addressing","IP supports packet delivery between networks; routers forward using the destination address.",{Source:source,Destination:destination,"Data unit":"packet"}),
   step("Add a local link frame","The link frame reaches a next hop on this local link; its addresses are distinct from end-to-end IP addresses.",{"Data unit":"frame","Next hop":"local gateway"}),
  ];
  return {frames,result:`application data → ${transportUnit} → IP packet → link frame`};
 }
 const layer=choice(input.layer,["application","presentation","session","physical","link","network","transport"]),medium=choice(input.medium,["fiber","copper","radio"]);
 const unit={application:"data",presentation:"data",session:"data",physical:"bits",link:"frame",network:"packet",transport:"segment"}[layer];
 const detail={application:"Application functions support a user-visible service such as a web request.",presentation:"Representation concerns include encoding, serialization and encryption; real protocols can span layers.",session:"Session functions organize dialogs and checkpoints conceptually; many real systems implement these elsewhere.",physical:`Encoded bits are carried as ${medium==="fiber"?"optical pulses":medium==="copper"?"electrical signals":"radio signals"}.`,link:"A local Ethernet link carries frames identified by link-layer addresses.",network:"IP routers forward packets using logical addresses between networks.",transport:"Transport protocols use ports; TCP is a byte stream and UDP carries datagrams."}[layer];
 return {frames:[step("Inspect the delivery scope","The OSI model is a conceptual seven-layer reference; real protocol boundaries do not always map one-to-one.",{Layer:layer,Medium:medium}),step("Identify the data unit",detail,{Unit:unit})],result:unit};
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
 const ip=ipv4(input.ip),prefix=whole(input.prefix,0,32),mode=choice(input.mode,["width","bits","size","network","broadcast"]),block=ipBlock(ip,prefix);
 const value=mode==="width"?32:mode==="bits"?32-prefix:mode==="size"?block.size:mode==="network"?ipText(block.network):prefix>=31?"not conventional":ipText(block.broadcast);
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
 const target=ipText(same?destination:gateway);
 if(input.mode==="arp"){
  const peerMac=String(input.peerMac??"").trim().toLowerCase(),gatewayMac=String(input.gatewayMac??"").trim().toLowerCase(),validMac=v=>/^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$/.test(v);
  if(!validMac(peerMac)||!validMac(gatewayMac))throw Error("Use fixture MAC addresses in six-octet hexadecimal form.");
  const mac=same?peerMac:gatewayMac;
  return {frames:[step("Compare the destination subnet","ARP resolves an IPv4 address on the local link; remote destinations use the local gateway as the link target.",{Local:ipText(local),Destination:ipText(destination),Prefix:prefix,"Same subnet":same?"yes":"no"}),step("Select the next-hop IPv4 address",same?"The destination is local, so resolve that peer address.":"The destination is remote, so resolve the gateway's local interface, not the remote host.",{"ARP target IP":target}),step("Exchange ARP request and reply","This is a bounded fixture trace, not a live ARP request.",{"Who has":target,"Reply MAC":mac}),step("Build the local Ethernet frame","The frame addresses one local hop; the IP packet retains the end-to-end destination.",{"Destination MAC":mac,"IP destination":ipText(destination)})],result:mac};
 }
 return {frames:[step("Compare subnet prefixes","The fixture uses one connected subnet and one gateway for remote destinations.",{Local:ipText(local),Destination:ipText(destination),Prefix:prefix}),step("Resolve local link target",same?"Resolve the destination IP to its link-layer address.":"Resolve the gateway IP to its link-layer address; the end-to-end IP destination remains remote.",{"Link target IP":target})],result:target};
}
function switchForward(input){
 const mode=choice(input.mode,["learn","known","flood","vlan"]),incoming=whole(input.incoming,1,8),ports=String(input.ports).trim().split(",").map(v=>whole(v,1,8));
 if(!ports.includes(incoming)||new Set(ports).size!==ports.length)throw Error("Use distinct eligible ports including the incoming port.");
 if(mode==="learn")return {frames:[step("Receive a frame","Learn the source MAC location from the ingress port.",{"Source MAC":"A",Ingress:incoming}),step("Update forwarding table","The source mapping is refreshed.",{"A → port":incoming})],result:incoming};
 if(mode==="known"){
  const target=whole(input.target,1,8),mac=String(input.mac??"B").trim().toUpperCase();
  if(!ports.includes(target)||target===incoming||!/^[0-9A-F]{1,12}$/.test(mac))throw Error("Use a known destination MAC on a different eligible port.");
  return {frames:[step("Look up the destination MAC","The forwarding table already maps this known unicast to one port in this VLAN.",{"Destination MAC":mac,"Ingress port":incoming,"Table entry":target}),step("Forward the frame","A known unicast is sent toward the recorded port, not flooded to every port.",{"Egress port":target,"Other ports":"not forwarded"})],result:target};
 }
 const forwarded=ports.filter(p=>p!==incoming);
 return {frames:[step("Identify eligible egress ports",mode==="vlan"?"The fixture includes only ports in the incoming VLAN. Other VLANs are isolated.":"The unknown destination is absent from the forwarding table.",{Ingress:incoming,Eligible:ports.join(",")}),step("Flood except ingress","Send copies to the eligible forwarding ports other than the ingress.",{Ports:forwarded.join(",")||"none"})],result:forwarded.length};
}
function bridgeLoop(input){
 const redundant=choice(input.redundant,["forwarding","blocked"]);
 return {frames:[step("Inspect a triangle of bridges","With all three links forwarding there is a layer-two cycle.",{RedundantLink:redundant}),step("Apply the tree state","A nonforwarding redundant link breaks the forwarding cycle in this fixture.",{Cycle:redundant==="blocked"?"no":"yes"})],result:redundant==="blocked"?"no cycle":"cycle"};
}
function dnsAlias(input){
 const kind=choice(input.kind,["a","cname","mx","ptr"]),host=String(input.host).trim(),target=String(input.target).trim();
 const valid=s=>s.length<=253&&s.split(".").every(l=>/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$/.test(l));
 if(!valid(host))throw Error("Use an ordinary DNS owner name without a trailing dot.");
 if(kind==="a")ipv4(target);else if(!valid(target))throw Error("Use an ordinary DNS target name without a trailing dot.");
 return {frames:[step("Read the resource record",kind==="a"?"An A record maps a DNS owner name to an IPv4 address.":kind==="cname"?"CNAME maps an alias to a canonical hostname. Resolve the target's address separately.":kind==="mx"?"MX identifies a mail exchanger; preference and its address records matter for delivery. This fixture has one exchanger.":"PTR maps a reverse DNS owner name to a hostname. Reverse names are derived from IP addresses.",{Owner:host,Type:kind.toUpperCase()}),step("Inspect record data","This is a supplied record in a teaching fixture, not a live DNS lookup.",{Target:target})],result:target};
}
function reverseDns(input){
 const address=ipv4(input.ip),parts=ipText(address).split("."),owner=parts.reverse().join(".")+".in-addr.arpa";
 return {frames:[step("Reverse the IPv4 octets","IPv4 reverse DNS uses the in-addr.arpa namespace.",{Address:ipText(address)}),step("Form the PTR query owner","A PTR record may return a hostname if configured; this fixture computes the query name only.",{Owner:owner})],result:owner};
}
function dhcpStage(input){
 const completed=whole(input.completed,0,4),steps=["DISCOVER","OFFER","REQUEST","ACK"],states=["unconfigured","discovered","offered","requested","configured"];
 const frames=[step("Begin an initial DHCP exchange","This simplified IPv4 client selects a single offered lease.",{State:"unconfigured"})];
 for(let i=0;i<completed;i++)frames.push(step("Process DHCP"+steps[i],"The fixture assumes valid delivered messages and no competing offer or error.",{State:states[i+1]}));
 return {frames,result:completed===4?"configured":steps[completed]};
}
function httpMethod(input){
 const operation=choice(input.operation,["retrieve","replace","submit","patch"]);
 const method={retrieve:"GET",replace:"PUT",submit:"POST",patch:"PATCH"}[operation];
 const detail={retrieve:"GET requests retrieval; its defined semantics are safe, although incidental logging can occur.",replace:"PUT requests creation or complete replacement of the state at a known target URI and is idempotent by its defined semantics.",submit:"POST asks the target resource to process the representation according to its own semantics.",patch:"PATCH applies partial modifications; it is not generally idempotent."}[operation];
 return {frames:[step("Read the client's intent",detail,{Operation:operation}),step("Choose the request method","The method expresses the request semantics, not a guarantee of server implementation.",{Method:method})],result:method};
}
function httpStatus(input){
 const scenario=choice(input.scenario,["created","missing-auth","forbidden","missing"]);
 const status={created:201,"missing-auth":401,forbidden:403,missing:404}[scenario];
 const detail={created:"The request created a resource; a Location header can identify the new resource.","missing-auth":"The request lacks valid authentication credentials; a 401 response includes an authentication challenge.",forbidden:"The server understands the request but refuses to fulfill it, such as insufficient authorization.",missing:"The target resource is not found, or the server is unwilling to disclose its existence."}[scenario];
 return {frames:[step("Read the server situation",detail,{Scenario:scenario}),step("Inspect the modeled status","This is a semantic example, not an observed HTTP response.",{Status:status})],result:status};
}
function tlsIdentity(input){
 const requested=String(input.requested).trim().toLowerCase(),certificate=String(input.certificate).trim().toLowerCase(),trusted=choice(input.trusted,["yes","no"]);
 if(!requested||!certificate||requested.length>253||certificate.length>253)throw Error("Use nonempty fixture hostnames.");
 const accepted=requested===certificate&&trusted==="yes";
 return {frames:[step("Check the fixture identity","This teaching case assumes one exact DNS SAN and checks trust status supplied by the fixture. Real validation includes validity, chains, hostname rules and policy.",{Requested:requested,Certificate:certificate,Trusted:trusted}),step("Accept the modeled identity only when both checks pass","A different hostname or untrusted certificate fails this bounded check.",{Decision:accepted?"accepted":"rejected"})],result:accepted?"accepted":"rejected"};
}
function tlsTrafficKeys(input){
 const sender=String(input.sender).trim(),receiver=String(input.receiver).trim();
 if(!/^[A-Za-z0-9]{1,12}$/.test(sender)||!/^[A-Za-z0-9]{1,12}$/.test(receiver))throw Error("Use simple key identifiers; do not enter real secrets.");
 const match=sender===receiver;
 return {frames:[step("Read one traffic direction","Symmetric AEAD uses the corresponding secret key for encrypting and decrypting a traffic direction. These are illustrative key identifiers, not secret material.",{Sender:sender,Receiver:receiver}),step("Compare the configured keys","Matching identifiers is necessary in this fixture. Real decryption also checks nonce, ciphertext, associated data and authentication tag.",{Result:match?"matches":"mismatch"})],result:match?"matches":"mismatch"};
}
function authenticatedRecord(input){
 const changed=choice(input.changed,["yes","no"]),key=choice(input.key,["matching","wrong"]);
 const accept=changed==="no"&&key==="matching";
 return {frames:[step("Receive an AEAD record","This example assumes a valid original authenticated ciphertext, correct nonce and associated data. A changed ciphertext or wrong key fails authentication except for negligible forgery probability.",{CiphertextChanged:changed,Key:key}),step("Use the authentication result","Reject unauthenticated plaintext. This models an expected outcome; no cryptographic operation is performed.",{Decision:accept?"accepted":"rejected"})],result:accept?"accepted":"rejected"};
}
function forwardSecrecy(input){
 const exchange=choice(input.exchange,["ephemeral","static"]),compromise=choice(input.compromise,["long-term","session"]);
 const risk=compromise==="session"||exchange==="static";
 return {frames:[step("Distinguish long-term and ephemeral secrets","The ephemeral authenticated key exchange fixture assumes session secrets were securely erased; the contrasting static key exchange depends on a later-compromised long-term decryption key.",{Exchange:exchange,Compromised:compromise}),step("Assess a captured past session","Forward secrecy protects past session keys against later long-term key compromise under these assumptions; it does not protect a compromised session secret.",{PastSession:risk?"at risk":"protected under assumptions"})],result:risk?"at risk":"protected under assumptions"};
}
export const cnModels={dnsAlias,reverseDns,dhcpStage,httpMethod,httpStatus,tlsIdentity,tlsTrafficKeys,authenticatedRecord,forwardSecrecy,networkLayer,tcpHandshake,byteAck,retransmit,halfClose,receiveWindow,congestionWindow,udpDatagram,portDelivery,addressClass,natFlow,subnetMath,routeLookup,ttlHops,localNextHop,switchForward,bridgeLoop};
