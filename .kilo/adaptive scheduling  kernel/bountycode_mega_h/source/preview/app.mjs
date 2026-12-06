import {mountStudio} from './studio.mjs';
async function fetchJSON(path,data){const r=await fetch(path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');return j;}
mountStudio(document.getElementById('studio'),{list:()=>fetchJSON('/api/missions'),start:mission_id=>fetchJSON('/api/session',{mission_id}),view:id=>fetchJSON('/api/session/'+encodeURIComponent(id)),act:(id,a)=>fetchJSON('/api/session/'+encodeURIComponent(id),a)},{preview:true});
