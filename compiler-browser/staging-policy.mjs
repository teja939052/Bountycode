// Same semantics as the runtime's exact-origin / subdomain checks.
export function allowedParent(policy,origin){
 const u=new URL(origin);
 if(u.protocol!=="https:"||u.origin!==origin||!Array.isArray(policy.parents)||!Array.isArray(policy.parentSuffixes))return false;
 return policy.parents.includes(origin)||policy.parentSuffixes.some(s=>typeof s==="string"&&s.startsWith(".")&&u.hostname.toLowerCase().endsWith(s));
}
export function frameAncestorSources(csp){
 const directive=String(csp||"").split(";").map(x=>x.trim().split(/\s+/)).find(x=>x[0]?.toLowerCase()==="frame-ancestors");
 return directive?directive.slice(1):null;
}
export function expectedPolicySources(policy){
 return [...policy.parents,...policy.parentSuffixes.map(s=>"https://*"+s)].sort();
}
