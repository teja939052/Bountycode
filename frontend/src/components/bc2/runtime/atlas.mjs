export function validateAtlas(map) {
 if (!Array.isArray(map.nodes)||!Array.isArray(map.edges)||map.nodes.length<2||map.nodes.length>24) throw Error('Invalid atlas');
 const ids=new Set(map.nodes.map(n=>n.id));
 if(ids.size!==map.nodes.length||map.nodes.some(n=>typeof n.id!=='string'||!n.label||!n.description)) throw Error('Invalid nodes');
 if(map.edges.some(e=>!ids.has(e.source)||!ids.has(e.target)||e.source===e.target||!e.label)) throw Error('Invalid relationship');
 return map;
}
export function neighbors(map,id){validateAtlas(map);if(!map.nodes.some(n=>n.id===id))throw Error('Unknown node');return map.edges.filter(e=>e.source===id||e.target===id);}
export function publicActivity(record){return {id:record.id,prompt:record.prompt,options:record.options?.map(({id,label})=>({id,label})),code:record.code};}
