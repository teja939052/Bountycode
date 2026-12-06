// Only local, non-auth application destinations may be restored after signing in.
const BASE="https://bountycode.invalid";
export function safeReturnTo(value:unknown):string {
  if(typeof value!=="string" || !value.startsWith("/") || value.startsWith("//") || /[\\\u0000-\u001f\u007f]/.test(value)) return "/dashboard";
  try {
    const url=new URL(value,BASE);
    if(url.origin!==BASE || /^\/(?:api|login|register|onboarding|forgot-password|reset-password)(?:\/|$)/i.test(url.pathname) || /%2f|%5c/i.test(url.pathname))return "/dashboard";
    return url.pathname+url.search+url.hash;
  }catch{return "/dashboard";}
}
export function returnState(location:{pathname:string;search:string;hash:string}){
  return {returnTo:safeReturnTo(location.pathname+location.search+location.hash)};
}
