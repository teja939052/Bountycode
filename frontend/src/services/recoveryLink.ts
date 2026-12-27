// Read the credential fragment before installing telemetry. Never persist it.
export type RecoveryLink = {token:string;email:string};
let link:RecoveryLink = {token:"",email:""};
export function parseRecoveryLink(fragment:string):RecoveryLink {
  const params=new URLSearchParams(fragment.replace(/^#/,""));
  const token=params.get("token")||"",email=params.get("email")||"";
  return token.length<=256&&email.length<=254?{token,email}:{token:"",email:""};
}
export function captureRecoveryLink(){
  if(typeof window==="undefined"||window.location.pathname!=="/reset-password")return;
  link=parseRecoveryLink(window.location.hash);
  const safe=window.location.search==="?mode=owner"?"?mode=owner":"";
  window.history.replaceState(window.history.state,"",window.location.pathname+safe);
}
export function getRecoveryLink():RecoveryLink{return {...link};}
export function clearRecoveryLink(){link={token:"",email:""};}
