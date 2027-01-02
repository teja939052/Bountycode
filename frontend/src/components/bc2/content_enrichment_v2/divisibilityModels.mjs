// Formative divisibility and interval arithmetic. Explicit digit and positive
// divisor domains; no general symbolic evaluator or official grader.
function whole(raw,label,min,max){
 if((typeof raw!=='number'&&typeof raw!=='string')||! /^[+-]?\d+$/.test(String(raw).trim()))throw Error(`Enter ${label} as a whole number.`);
 const n=Number(raw);
 if(!Number.isSafeInteger(n)||n<min||n>max)throw Error(`${label} must be ${min}–${max}.`);
 return n===0?0:n;
}
function missingDigit(input,divisor){
 const left=whole(input.left,'first digit',1,9),right=whole(input.right,'last digit',0,9);
 const candidates=Array.from({length:10},(_,x)=>{
   const number=100*left+10*x+right;
   const ruleValue=divisor===9?left+x+right:left-x+right;
   return {x,number,ruleValue,valid:ruleValue%divisor===0};
 });
 const valid=candidates.filter(c=>c.valid);
 const rule=divisor===9?'Sum all decimal digits.':'Add the first and last digits and subtract the middle digit.';
 const rows=candidates.map(c=>[c.x,c.number,c.ruleValue,c.valid?'Divisible':'Not divisible']);
 const headers=['Missing digit','Complete number',divisor===9?'Digit sum':'Alternating sum','Rule result'];
 const frames=[
  {title:`Replace the middle digit in ${left}x${right}`,detail:`The first digit is nonzero; x ranges from 0 through 9. ${rule} The resulting value must be divisible by ${divisor}.`,cells:[],stage:'domain'},
  {title:'Test every digit',detail:'Retain all matching candidates before selecting the requested digit. Zero is a permitted middle digit.',cells:[],headers,rows,rowIds:candidates.map(c=>String(c.x)),stage:'eliminate'},
  {title:'Inspect the matching digits',detail:valid.length===0?'No digit satisfies this constraint.':
    `Valid digits: ${valid.map(c=>c.x).join(', ')}. ${divisor===9?`The smallest is ${valid[0].x}.`:'The matching digit is unique within 0–9.'}`,
   cells:[{label:'Matching digit count',value:String(valid.length),active:true}],headers,rows:valid.map(c=>[c.x,c.number,c.ruleValue,'Divisible']),rowIds:valid.map(c=>String(c.x)),stage:'conclusion'},
 ];
 return {frames,result:valid.length?valid[0].x:null};
}
function countMultiples(input){
 const left=whole(input.left,'inclusive lower bound',-1000000,1000000);
 const right=whole(input.right,'inclusive upper bound',-1000000,1000000);
 const d=whole(input.divisor,'positive divisor',1,1000000);
 if(left>right)throw Error('The lower bound cannot exceed the upper bound.');
 const lo=Math.ceil(left/d)||0,hi=Math.floor(right/d)||0;
 const count=Math.max(0,hi-lo+1);
 const frames=[
  {title:'Convert the value interval into multiplier bounds',detail:`A multiple is ${d} × k for an integer k. Solving ${left} ≤ ${d}k ≤ ${right} gives k ≥ ceil(${left}/${d}) and k ≤ floor(${right}/${d}).`,cells:[],
   headers:['Bound','Multiplier','Multiple'],rows:[['First candidate',lo,d*lo],['Last candidate',hi,d*hi]],rowIds:['first','last'],stage:'bounds'},
  {title:'Count the inclusive range',detail:count===0?'The first multiplier exceeds the last; no multiple lies in the interval.':
   `${hi} − (${lo}) + 1 = ${count}. Both endpoint multipliers are included. Negative multiples and zero count when they belong to the interval.`,
   cells:[{label:'Inclusive count',value:String(count),active:true}],stage:'count'},
  {title:'Verify using prefix-floor difference',detail:`floor(${right}/${d}) − floor((${left} − 1)/${d}) = ${Math.floor(right/d)} − (${Math.floor((left-1)/d)}) = ${count}.`,cells:[],stage:'compare'},
 ];
 return {frames,result:count};
}
function largestMultiple(input){
 const n=whole(input.bound,'inclusive upper bound',-1000000,1000000);
 const d=whole(input.divisor,'positive divisor',1,1000000);
 const q=Math.floor(n/d)||0,answer=q*d,next=(q+1)*d;
 return {frames:[
  {title:'Divide the bound by the divisor',detail:`Use floor, not truncation toward zero: k = floor(${n}/${d}) = ${q}.`,cells:[{label:'Multiplier',value:String(q),active:true}]},
  {title:'Compare adjacent multiples',detail:`${answer} ≤ ${n} < ${next}. The next multiple exceeds the bound, so this is the largest integer multiple not exceeding it.`,cells:[],
   headers:['Multiplier','Multiple','Relation to bound'],rows:[[q,answer,'At or below'],[q+1,next,'Above']],rowIds:['selected','next']},
 ],result:answer};
}
export const divisibilityModels={
 missingDigitNine:input=>missingDigit(input,9),
 missingDigitEleven:input=>missingDigit(input,11),
 countInclusiveMultiples:countMultiples,
 largestMultipleAtMost:largestMultiple,
};
