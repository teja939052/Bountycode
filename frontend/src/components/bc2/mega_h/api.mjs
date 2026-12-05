// Host injects token retrieval; no anonymous fallback or local answer keys.
export function discoveryApi(base, token, request=fetch){
  const root=base.replace(/\/$/,'');
  async function call(path,body){
    const auth=await token(); if(typeof auth!=='string'||!auth.trim()) throw Error('Sign in required');
    const r=await request(root+path,{method:body===undefined?'GET':'POST',headers:{Authorization:`Bearer ${auth}`,...(body===undefined?{}:{'Content-Type':'application/json'})},...(body===undefined?{}:{body:JSON.stringify(body)}),cache:'no-store'});
    if(!r.ok)throw Error(r.status===409?'Refresh your session and try again':`Request failed (${r.status})`);
    return r.json();
  }
  return Object.freeze({list:()=>call('/missions'),start:mission_id=>call('/session',{mission_id}),view:id=>call('/session/'+encodeURIComponent(id)),act:(id,a)=>call('/session/'+encodeURIComponent(id),a),journey:()=>call('/journey')});
}
