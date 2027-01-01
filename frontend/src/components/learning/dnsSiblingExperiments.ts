import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

type DnsSiblingId=
  |"kinetic.batch09.cn.001.v1"
  |"kinetic.cn.extension.042.v3"
  |"kinetic.cn.extension.043.v3"
  |"kinetic.cn.extension.046.v3"
  |"kinetic.cn.extension.047.v3"
  |"kinetic.cn.extension.048.v3";

function dnsProfile(title:string,predictionLabel:string,recordType:"A"|"AAAA",answer:string,ttl:string,elapsed:string,cache:"present"|"empty"):TeachingCapabilityProfile {
  return {
    engine:"dnsResolution",title,predictionLabel,resultLabel:"Upstream DNS stages",
    fields:[
      {key:"host",label:"DNS hostname",initial:"example.com",help:"Enter a valid DNS hostname."},
      {key:"recordType",label:"Address record type",initial:recordType,help:"A maps a name to IPv4; AAAA maps a name to IPv6."},
      {key:"answer",label:"Record answer",initial:answer,help:"Enter an address matching the selected DNS record type."},
      {key:"ttl",label:"Authoritative TTL (seconds)",initial:ttl,help:"The TTL is the normal maximum cache lifetime for this record."},
      {key:"elapsed",label:"Elapsed cache time (seconds)",initial:elapsed,help:"An entry expires when elapsed cache time reaches its TTL."},
      {key:"cache",label:"Recursive resolver cache",initial:cache,help:"Use present for a cache entry or empty for no cached answer."},
    ],
  };
}

export const dnsSiblingExperiments:Readonly<Record<DnsSiblingId,TeachingCapabilityProfile>>=Object.freeze({
  "kinetic.batch09.cn.001.v1":dnsProfile(
    "Reuse a DNS answer before its TTL expires",
    "How many upstream DNS stages are needed while this cached record is valid?",
    "A","192.0.2.1","60","40","present",
  ),
  "kinetic.cn.extension.042.v3":dnsProfile(
    "Map a DNS name to an IPv4 address",
    "How many upstream stages does this cache-miss lookup use?",
    "A","192.0.2.1","60","0","empty",
  ),
  "kinetic.cn.extension.043.v3":dnsProfile(
    "Map a DNS name to an IPv6 address",
    "How many upstream stages does this cache-miss lookup use?",
    "AAAA","2001:db8::1","60","0","empty",
  ),
  "kinetic.cn.extension.046.v3":dnsProfile(
    "Track a DNS record's cache lifetime",
    "How many upstream stages are needed while this TTL remains valid?",
    "A","192.0.2.1","300","0","present",
  ),
  "kinetic.cn.extension.047.v3":dnsProfile(
    "Follow recursive DNS resolution",
    "How many upstream DNS server stages does this cache miss use?",
    "A","192.0.2.1","300","0","empty",
  ),
  "kinetic.cn.extension.048.v3":dnsProfile(
    "Locate the authoritative source for a DNS zone",
    "How many upstream stages reach the authoritative answer?",
    "A","192.0.2.1","300","0","empty",
  ),
});
