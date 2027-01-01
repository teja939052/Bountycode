// Teaching-only recursive DNS/cache model. It makes no network requests.
const hostnamePattern=/^(?=.{1,253}\.?$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.?$/;
function integer(value,label,min=0,max=86400){
  if(String(value??"").trim()===""||!Number.isSafeInteger(Number(value))||Number(value)<min||Number(value)>max)throw Error(`${label} must be a whole number from ${min} to ${max}.`);
  return Number(value);
}
function ipv4(value){
  const parts=String(value).split(".");
  return parts.length===4&&parts.every(part=>/^(?:0|[1-9]\d{0,2})$/.test(part)&&Number(part)<=255);
}
function ipv6(value){
  const text=String(value);
  if(!text||text.includes(".")||text.includes(":::")||text.split("::").length>2)return false;
  const compressed=text.includes("::"),groups=text.split(":").filter(Boolean);
  if(groups.some(group=>!/^[0-9a-fA-F]{1,4}$/.test(group)))return false;
  return compressed?groups.length<8:groups.length===8;
}
function frame(title,detail,component,state){
  return {title,detail,headers:["Component","Observed state"],rows:[[component,state]],stage:title,
    cells:[{label:component,value:state,active:false}]};
}

export function dnsResolution(values){
  const host=String(values.host??"").trim().toLowerCase();
  const recordType=String(values.recordType??"").trim().toUpperCase();
  const answer=String(values.answer??"").trim();
  const ttl=integer(values.ttl,"Authoritative TTL");
  const elapsed=integer(values.elapsed,"Elapsed time");
  const cache=String(values.cache??"").trim().toLowerCase();
  if(!hostnamePattern.test(host))throw Error("Enter a DNS hostname with valid labels.");
  if(recordType!=="A"&&recordType!=="AAAA")throw Error("Choose A or AAAA for this address-resolution model.");
  if(recordType==="A"&&!ipv4(answer))throw Error("A records need a valid IPv4 address.");
  if(recordType==="AAAA"&&!ipv6(answer))throw Error("AAAA records need a valid IPv6 address.");
  if(cache!=="present"&&cache!=="empty")throw Error("Choose whether the recursive resolver has a cache entry.");

  const hit=cache==="present"&&elapsed<ttl;
  const remaining=hit?ttl-elapsed:0;
  const frames=[
    frame("Browser requests a DNS record",`The browser needs the ${recordType} record for ${host}. DNS returns an address record; it does not send the HTTP request.`,"Browser",`${recordType} ${host}`),
    frame("Stub resolver forwards the question","The configured recursive resolver is asked to find this record.","Stub resolver",`Query ${host} · ${recordType}`),
  ];
  if(hit){
    frames.push(frame("Recursive resolver uses its cache",`The cached ${recordType} answer still has ${remaining} seconds of TTL remaining, so the resolver can normally reuse it without asking an upstream DNS server.`,"Recursive resolver",`${recordType} ${answer} · ${remaining}s remaining`));
  }else{
    frames.push(frame(cache==="present"?"Cached record expires":"Cache miss",cache==="present"?`Elapsed time ${elapsed}s reached the ${ttl}s TTL. The old cache entry is not reused.`:"No usable entry is present in this resolver cache.","Recursive resolver",cache==="present"?"Expired entry":"No entry"));
    frames.push(frame("Ask a root server","The resolver begins a fresh iterative lookup and receives a referral toward the name's TLD.","Root DNS server","Referral to TLD server"));
    frames.push(frame("Ask a TLD server","The resolver follows the referral and receives a delegation to the authoritative zone server.","TLD DNS server","Delegation to authoritative server"));
    frames.push(frame("Ask the authoritative server",`The authoritative server for ${host} returns the requested ${recordType} record.`,"Authoritative DNS server",`${recordType} ${answer} · TTL ${ttl}s`));
    frames.push(frame("Cache the answer",`The resolver can normally retain this answer for ${ttl} seconds, subject to DNS policy and any later authoritative change.`,"Recursive resolver",`${recordType} ${answer} · expires after ${ttl}s`));
  }
  frames.push(frame("Return the address to the browser","The browser receives the address. It can then begin the separate HTTP connection to that address.","Browser",answer));
  return {frames,result:hit?0:3};
}
