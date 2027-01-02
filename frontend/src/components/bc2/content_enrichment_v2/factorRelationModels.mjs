// Domain-specific wrappers around the existing Euclidean gcd/lcm operation.
// Inject the canonical engine operation at registration; do not duplicate it.
function positive(raw,label,max) {
 if((typeof raw!=='string'&&typeof raw!=='number')||! /^\d+$/.test(String(raw).trim()))throw Error(`Enter ${label} as a positive whole number.`);
 const n=Number(raw);
 if(!Number.isSafeInteger(n)||n<1||n>max)throw Error(`${label} must be 1–${max}.`);
 return n;
}
const cell=(label,value,active=false)=>({label,value:String(value),active});
// The shared Euclidean model emits numeric cell values and positional labels.
// Preserve the exact algorithm trace, but adapt its display cells to the notebook
// string contract, with meaningful quantities instead of positional indices.
function replayGcdFrames(computed) {
 return computed.frames.map(frame=>{
  const names=frame.cells.length===3?['Dividend','Divisor','Remainder']:
    frame.cells.length===2?['GCD','Remainder']:null;
  return {...frame,cells:frame.cells.map((entry,i)=>({
   ...entry,label:names&&entry.label===String(i)?names[i]:entry.label,value:String(entry.value),
  }))};
 });
}
function checkFrame(a,b,g,l) {
 return {title:'Verify the factor relationship',detail:`${g} × ${l} = ${a} × ${b}. For positive integers, gcd × lcm equals their product.`,cells:[],
  headers:['Values','Product'],rows:[['GCD × LCM',g*l],['First × second',a*b]],rowIds:['gcd-lcm','inputs']};
}
export function createFactorRelationModels(gcdOperation){
 if(typeof gcdOperation!=='function')throw Error('Existing gcd teaching operation required.');
 function direct(input,kind){
  const a=positive(input.a,'first count or interval',100000),b=positive(input.b,'second count or interval',100000);
  const computed=gcdOperation({a,b}),{gcd:g,lcm:l}=computed.result;
  const interpretation=kind==='grouping'?{
   title:'Interpret the greatest common divisor',detail:`A group size of ${g} divides both collections exactly, producing ${a/g} and ${b/g} groups. It is the largest possible equal positive group size.`,
   cells:[cell('Largest group size',g,true)],
   headers:['Collection items','Equal group size','Groups'],rows:[[a,g,a/g],[b,g,b/g]],rowIds:['first','second'],
  }:{
   title:'Find the first simultaneous recurrence',detail:`Both alarms ring together at minute 0. The next positive shared ring occurs at ${l} minutes, after ${l/a} and ${l/b} intervals respectively.`,
   cells:[cell('Next shared minute',l,true)],
   headers:['Period (minutes)','Intervals to next common ring','Shared time (minutes)'],rows:[[a,l/a,l],[b,l/b,l]],rowIds:['first','second'],
  };
  return {frames:[...replayGcdFrames(computed),checkFrame(a,b,g,l),interpretation],result:kind==='grouping'?g:l};
 }
 function inverse(input){
   const a=positive(input.a,'known positive integer',100000),g=positive(input.gcd,'claimed GCD',100000),
     l=positive(input.lcm,'claimed LCM',10000000000);
   const product=BigInt(g)*BigInt(l);
   const integral=product%BigInt(a)===0n;
   const rawCandidate=integral?product/BigInt(a):null;
   const frames=[{
     title:'Use the necessary product identity',detail:`If the claimed GCD and LCM are correct, the second value must be (${g} × ${l}) ÷ ${a}.`,
     cells:[cell('GCD × LCM',product),cell('Known integer',a)],
   }];
   if(rawCandidate===null){
     frames.push({title:'Reject a nonintegral candidate',detail:'The exact quotient is not an integer; no positive integer pair has the stated values.',cells:[]});
     return {frames,result:null};
   }
   if(rawCandidate>100000n)throw Error('The implied second value exceeds this teaching model’s supported bound of 100000; this is not a proof of inconsistency.');
   const b=Number(rawCandidate);
   const checked=gcdOperation({a,b});
   frames.push({title:'Compute the only possible second value',detail:`The product identity proposes ${b}, but it is necessary, not sufficient. Recompute both the GCD and LCM to verify.`,cells:[cell('Candidate',b,true)]},
     ...replayGcdFrames(checked));
   const valid=checked.result.gcd===g && checked.result.lcm===l;
   frames.push({title:'Check the original claims',detail:valid?`Both claims match the computed pair (${a}, ${b}).`:'At least one original claim fails. The product identity alone cannot certify this candidate.',cells:[],
     headers:['Property','Claimed','Computed','Agreement'],rows:[['GCD',g,checked.result.gcd,g===checked.result.gcd?'Match':'Mismatch'],['LCM',l,checked.result.lcm,l===checked.result.lcm?'Match':'Mismatch']],rowIds:['gcd','lcm']});
   return {frames,result:valid?b:null};
 }
 return {
  equalSizeGrouping:input=>direct(input,'grouping'),
  simultaneousRecurrence:input=>direct(input,'recurrence'),
  recoverFactorPartner:inverse,
 };
}
