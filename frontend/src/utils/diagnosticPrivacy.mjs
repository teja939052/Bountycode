// Keep production diagnostic data intentionally low-cardinality.
export function diagnosticCategory(value){
 const text=typeof value==="string"?value:"";
 if(/timeout|taking longer/i.test(text))return "timeout";
 if(/abort|cancel/i.test(text))return "cancelled";
 if(/network|offline|failed to fetch/i.test(text))return "network";
 if(/session expired|session changed|unauthor/i.test(text))return "session";
 if(/chunk|dynamic import/i.test(text))return "asset_load";
 return "unexpected";
}
export function safeLocation(value){
 if(typeof value!=="string")return "/unknown";
 const path=value.replace(/^https?:\/\/[^/?#]+/i,"").split(/[?#]/,1)[0];
 const head=path.split("/").filter(Boolean)[0]||"";
 const groups=new Set(["dashboard","prepare","lessons","practice","mock-oa","auth","login","register","reset-password","compiler","today","admin","security"]);
 return groups.has(head)?"/"+head:head?"/other":"/";
}
