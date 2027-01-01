import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.cn.012.v1, networking.dns. The same trace
 * applies to the nearby A/AAAA, TTL-cache and recursive-resolution outcomes.
 */
export const dnsResolutionLessonId="kinetic.cn.012.v1" as const;

export const dnsResolutionProfile={
  engine:"dnsResolution",
  title:"Resolve an address through the DNS cache",
  predictionLabel:"Predict the number of upstream DNS server stages",
  resultLabel:"Upstream DNS stages",
  fields:[
    {key:"host",label:"DNS hostname",initial:"example.test",help:"Enter a hostname with ordinary ASCII DNS labels."},
    {key:"recordType",label:"Address record type",initial:"A",help:"A returns IPv4; AAAA returns IPv6. Other record types use different answer semantics."},
    {key:"answer",label:"Authoritative address",initial:"192.0.2.1",help:"Use an IPv4 address for A or an IPv6 address for AAAA."},
    {key:"ttl",label:"Authoritative TTL (seconds)",initial:"60",help:"TTL is the normal maximum cache lifetime, in seconds."},
    {key:"elapsed",label:"Seconds since this entry was cached",initial:"40",help:"A cached answer is reusable only while elapsed time is less than its TTL."},
    {key:"cache",label:"Recursive resolver cache",initial:"present",help:"Enter present or empty. The model treats a cache miss as one root, one TLD and one authoritative DNS stage."},
  ],
} satisfies TeachingCapabilityProfile;

export const dnsResolutionExperiments:Readonly<Record<typeof dnsResolutionLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [dnsResolutionLessonId]:dnsResolutionProfile,
});
