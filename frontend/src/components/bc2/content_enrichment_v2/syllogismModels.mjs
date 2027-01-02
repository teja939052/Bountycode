// Finite membership-region semantics for two or three named sets. Universal
// statements have no existential import. Used only for formative explanations.
function labels(raw){
 if(typeof raw!=='string')throw Error('Enter two or three comma-separated set names.');
 const values=raw.split(',').map(s=>s.trim());
 if(values.length<2||values.length>3||values.some(s=>! /^[A-Za-z][A-Za-z -]{0,23}$/.test(s))||new Set(values.map(s=>s.toLowerCase())).size!==values.length)throw Error('Use two or three distinct short set names, such as coders, learners, interns.');
 return values;
}
function statement(raw,n,optional=false){
 if(typeof raw!=='string')throw Error('Enter a categorical statement.');
 if(optional&&!raw.trim())return null;
 const parts=raw.trim().split(/\s+/),[kind,a,b]=parts;
 const letter=x=>typeof x==='string'&& /^[ABC]$/.test(x)&&x.charCodeAt(0)-65<n;
 if(kind==='exists'&&parts.length===2&&letter(a))return {kind,a:a.charCodeAt(0)-65};
 if(!['all','some','no','some-not'].includes(kind)||parts.length!==3||!letter(a)||!letter(b)||a===b)throw Error('Use all A B, some A B, no A B, some-not A B or exists A, with distinct named sets.');
 return {kind,a:a.charCodeAt(0)-65,b:b.charCodeAt(0)-65};
}
const isIn=(region,index)=>(region&(1<<index))!==0;
function matches(world,s){
 const has=(predicate)=>world.some(predicate);
 switch(s.kind){
 case 'all':return !has(r=>isIn(r,s.a)&&!isIn(r,s.b));
 case 'some':return has(r=>isIn(r,s.a)&&isIn(r,s.b));
 case 'no':return !has(r=>isIn(r,s.a)&&isIn(r,s.b));
 case 'some-not':return has(r=>isIn(r,s.a)&&!isIn(r,s.b));
 case 'exists':return has(r=>isIn(r,s.a));
 }
}
function describe(s,names){
 const a=names[s.a],b=names[s.b];
 switch(s.kind){
 case 'all':return `All ${a} are ${b}.`;
 case 'some':return `Some ${a} are ${b}.`;
 case 'no':return `No ${a} are ${b}.`;
 case 'some-not':return `Some ${a} are not ${b}.`;
 case 'exists':return `At least one member of ${a} exists.`;
 }
}
function categorical(input){
 const names=labels(input.sets),n=names.length;
 const premises=[statement(input.premise1,n),statement(input.premise2,n,true)].filter(Boolean);
 const query=statement(input.query,n);
 // Each nonzero membership mask denotes a disjoint region; only emptiness
 // matters for these categorical statements. The outside region is unrestricted.
 const regions=Array.from({length:(1<<n)-1},(_,i)=>i+1);
 const models=Array.from({length:1<<regions.length},(_,mask)=>regions.filter((_,i)=>(mask&(1<<i))!==0));
 const regionText=r=>names.map((name,i)=>isIn(r,i)?name:`not ${name}`).join(' ∩ ');
 function state(title,detail,worlds){
  return {title,detail,cells:[{label:'Feasible membership states',value:String(worlds.length),active:true}],
   headers:['Membership region','Consequence of clues'],rows:regions.map(r=>[regionText(r),worlds.length===0?'No feasible state':
    worlds.every(w=>w.includes(r))?'Required occupied':worlds.every(w=>!w.includes(r))?'Required empty':'May be occupied or empty']),
   rowIds:regions.map(String),stage:'constraint'};
 }
 let feasible=models;
 const frames=[state('Start with the distinct membership regions','A region may contain a witness or be empty. All sets may be empty; a universal statement alone does not assert existence.',feasible)];
 for(const premise of premises){
  const before=feasible.length;
  feasible=feasible.filter(w=>matches(w,premise));
  frames.push(state(`Apply premise: ${describe(premise,names)}`,`Remove ${before-feasible.length} incompatible membership states. Do not assume an occupied region unless the premises force it.`,feasible));
 }
 const yes=feasible.filter(w=>matches(w,query)),no=feasible.filter(w=>!matches(w,query));
 const outcome=feasible.length===0?'inconsistent premises':no.length===0?'must follow':yes.length===0?'contradicted':'not forced';
 const witness=world=>world.length?world.map(regionText).join(' ; '):'All named sets empty';
 let detail;
 if(outcome==='inconsistent premises')detail='No membership state satisfies every premise; this is inconsistency, not a certified conclusion.';
 else if(outcome==='must follow')detail='Every feasible membership state satisfies the proposed conclusion.';
 else if(outcome==='contradicted')detail='Every feasible membership state violates the proposed conclusion.';
 else detail='Both a supporting model and a countermodel satisfy the premises. The conclusion is not forced.';
 const examples=[...(yes.length?[['Supports conclusion',witness(yes[0])]]:[]),...(no.length?[['Violates conclusion',witness(no[0])]]:[])];
 frames.push({title:`Test conclusion: ${describe(query,names)}`,detail,cells:[
  {label:'Supports',value:String(yes.length)},{label:'Violates',value:String(no.length)},{label:'Conclusion status',value:outcome,active:true}],
  headers:['Feasible example','Occupied regions (others empty)'],rows:examples,rowIds:examples.map(row=>row[0]),stage:'conclusion'});
 return {frames,result:outcome};
}
export const syllogismModels={categoricalEntailment:categorical};
