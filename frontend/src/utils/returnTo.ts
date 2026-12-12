// Only local, non-auth application destinations may be restored after signing in.
const BASE="https://bountycode.invalid";
export function safeReturnTo(value:unknown):string {
  if(typeof value!=="string" || !value.startsWith("/") || value.startsWith("//") || /[\\\u0000-\u001f\u007f]/.test(value)) return "/dashboard";
  try {
    const url=new URL(value,BASE);
    // Dot-segment normalization can create a network-path reference.
    // Validate the returned pathname, not just the original input and parsed origin.
    if(url.origin!==BASE || url.pathname.startsWith("//") || /^\/(?:api|login|register|onboarding|forgot-password|reset-password)(?:\/|$)/i.test(url.pathname) || /%2f|%5c/i.test(url.pathname))return "/dashboard";
    return url.pathname+url.search+url.hash;
  }catch{return "/dashboard";}
}
export function returnState(location:{pathname:string;search:string;hash:string}){
  return {returnTo:safeReturnTo(location.pathname+location.search+location.hash)};
}
