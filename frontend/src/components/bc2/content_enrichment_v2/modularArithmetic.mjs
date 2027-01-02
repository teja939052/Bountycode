// Exact bounded integer-residue teaching operations. No evaluation of free-form
// arithmetic expressions or authority over independent assessment.
function integer(raw,label,min,max){
 if((typeof raw!=='number'&&typeof raw!=='string')||! /^[+-]?\d+$/.test(String(raw).trim()))throw Error(`Enter ${label} as a whole number.`);
 const n=Number(raw);
 if(!Number.isSafeInteger(n)||n<min||n>max)throw Error(`${label} must be between ${min} and ${max}.`);
 return n===0?0:n;
}
const mod=(n,m)=>((n%m)+m)%m;
const operations={
 add:{symbol:'+',label:'sum',apply:(a,b)=>a+b},
 subtract:{symbol:'−',label:'difference',apply:(a,b)=>a-b},
 multiply:{symbol:'×',label:'product',apply:(a,b)=>a*b},
};
function modular(input,op){
 const a=integer(input.a,'first integer',-100000,100000),b=integer(input.b,'second integer',-100000,100000);
 const m=integer(input.modulus,'positive modulus',1,100000);
 const rA=mod(a,m),rB=mod(b,m);
 const {symbol,label,apply}=operations[op],combined=apply(rA,rB)||0,answer=mod(combined,m);
 const original=apply(a,b)||0;
 const frames=[
  {title:'Reduce the two integers',detail:`A nonnegative remainder r must satisfy 0 ≤ r < ${m}; each integer equals a multiple of ${m} plus r.`,cells:[],
   headers:['Integer','Quotient','Nonnegative remainder'],rowIds:['a','b'],rows:[[a,(a-rA)/m,rA],[b,(b-rB)/m,rB]]},
  {title:`Apply the ${label} to residues`,detail:`(${a} ${symbol} ${b}) mod ${m} = (${rA} ${symbol} ${rB}) mod ${m}. Reduce again, especially when the intermediate value is negative or exceeds the modulus.`,
   cells:[{label:'Left residue',value:String(rA)},{label:'Right residue',value:String(rB)},{label:'Intermediate',value:String(combined),active:true}]},
  {title:'Normalize and verify the remainder',detail:`${combined} = ${(combined-answer)/m} × ${m} + ${answer}. Direct calculation gives the same nonnegative remainder.`,cells:[{label:'Remainder',value:String(answer),active:true}],
   headers:['Approach','Integer before final reduction','Quotient','Remainder'],rowIds:['residues','direct'],
   rows:[['Residues first',combined,(combined-answer)/m,answer],['Direct',original,(original-answer)/m,mod(original,m)]]},
 ];
 return {frames,result:answer};
}
function unitDigit(input){
 const base=integer(input.base,'nonnegative base',0,1000000);
 const exponent=integer(input.exponent,'positive exponent',1,1000000000);
 const factor=base%10,seen=new Map(),residues=[];
 let r=factor;
 while(!seen.has(r)){
   seen.set(r,residues.length);residues.push(r);r=(r*factor)%10;
 }
 const cycleStart=seen.get(r),cycleLength=residues.length-cycleStart;
 const zeroIndex=exponent-1;
 const index=zeroIndex<cycleStart?zeroIndex:cycleStart+(zeroIndex-cycleStart)%cycleLength;
 const answer=residues[index];
 const frames=[
   {title:'Keep only the unit digit of the base',detail:`Multiplication modulo 10 preserves the units digit. ${base} mod 10 = ${factor}.`,cells:[{label:'Base units digit',value:String(factor),active:true}]},
   {title:'Track the cycle of unit digits',detail:`Each residue is multiplied by ${factor} and reduced modulo 10. When a residue repeats, every subsequent residue repeats from that point.`,cells:[],
    headers:['Exponent','Unit digit','Next residue'],rows:residues.map((x,i)=>[i+1,x,(x*factor)%10]),rowIds:residues.map((_,i)=>String(i+1))},
   {title:'Select the exponent position',detail:`The repeating part starts at exponent ${cycleStart+1} with period ${cycleLength}. Exponent ${exponent} maps to displayed exponent ${index+1}; its unit digit is ${answer}. Positive exponents only.`,
    cells:[{label:'Selected exponent',value:String(index+1)},{label:'Unit digit',value:String(answer),active:true}],
    visual:{kind:'indexed_array',label:'Recorded unit digits (index 0 is exponent 1)',items:residues.map(String),changed:[index]}},
 ];
 return {frames,result:answer};
}
export const modularArithmeticModels={
 modularAddition:input=>modular(input,'add'),
 modularProduct:input=>modular(input,'multiply'),
 modularSubtraction:input=>modular(input,'subtract'),
 positivePowerUnitDigit:unitDigit,
};
