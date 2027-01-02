// Bounded exact-rational formative arithmetic. Never round an intermediate
// numerator or denominator; this is not an authoritative assessment grader.
function integer(raw,label,min,max){
 if((typeof raw!=='string'&&typeof raw!=='number')||! /^[+-]?\d+$/.test(String(raw).trim()))throw Error(`Enter ${label} as a whole number.`);
 const n=Number(raw);
 if(!Number.isSafeInteger(n)||n<min||n>max)throw Error(`${label} must be ${min}–${max}.`);
 return BigInt(n);
}
import {ratioText as text} from './rationalMath.mjs';
function frac(raw,label){
 if(typeof raw!=='string'||! /^\d{1,4}\/\d{1,4}$/.test(raw.trim()))throw Error(`Enter ${label} as a fraction like 1/3.`);
 const [n,d]=raw.trim().split('/').map(BigInt);
 if(d===0n||n>d)throw Error(`${label} must be between 0 and 1 with positive denominator.`);
 return [n,d];
}
function successiveRemaining(input){
 const initial=integer(input.initial,'initial whole quantity',0,1000000);
 const [a,b]=frac(input.first,'first fraction removed'),[c,d]=frac(input.second,'second fraction removed');
 const afterFirst=[initial*(b-a),b],afterSecond=[initial*(b-a)*(d-c),b*d];
 const wrong=initial*(b*d-a*d-c*b);
 const f=text(...afterFirst),answer=text(...afterSecond);
 return {frames:[
  {title:'Identify the original quantity',detail:`Start with ${initial} units. The first removed fraction ${a}/${b} uses the original quantity as its base.`,cells:[{label:'Original units',value:String(initial),active:true}]},
  {title:'Update the base after the first removal',detail:`Remaining = ${initial} × (${b-a}/${b}) = ${f}. The next fraction must apply to this remaining quantity.`,cells:[{label:'Remaining units',value:f,active:true}]},
  {title:'Apply the second fraction to the remainder',detail:`${f} × (${d-c}/${d}) = ${answer} units exactly. If items are indivisible and either remaining quantity is fractional, these inputs do not describe a feasible whole-item operation.`,cells:[{label:'Final remaining units',value:answer,active:true}]},
  {title:'Contrast the incorrect original-base shortcut',detail:'Subtracting both fractions of the original amount solves a different problem; compare the two computations. They coincide only in special cases such as a zero removal.',cells:[],
    headers:['Method','First base','Second base','Final units'],rows:[['Sequential (correct)',String(initial),f,answer],['Both original (different problem)',String(initial),String(initial),text(wrong,b*d)]],rowIds:['sequential','wrong-base']},
 ],result:answer};
}
function recurring(input,width){
 if(typeof input.block!=='string'||!new RegExp('^\\d{'+width+'}$').test(input.block))throw Error(`Enter exactly ${width} decimal digit(s), including any leading zero.`);
 const p=10n**BigInt(width),num=BigInt(input.block),den=p-1n;
 return {frames:[
  {title:'Represent the periodic decimal',detail:`Let x = 0.${input.block}${input.block}${input.block}…; the displayed block repeats forever.`,cells:[{label:'Repeating block',value:input.block,active:true}]},
  {title:'Align the repeated tails',detail:`Multiply x by ${p}. The fractional tail is still 0.${input.block}${input.block}… and the integer part is ${num}.`,cells:[],
   headers:['Expression','Integer part','Repeating fractional tail'],rows:[[`${p}x`,String(num),`0.${input.block}${input.block}…`],['x','0',`0.${input.block}${input.block}…`]],rowIds:['shifted','original']},
  {title:'Subtract exactly',detail:`Subtract x: ${den}x = ${num}, so x = ${num}/${den} = ${text(num,den)} after reduction. This prediction asks for the numerator before reduction.`,cells:[{label:'Unreduced numerator',value:String(num),active:true},{label:'Unreduced denominator',value:String(den)},{label:'Reduced value',value:text(num,den)}]},
 ],result:Number(num)};
}
function fractionInputs(input){
 return [
  integer(input.a,'first numerator',-10000,10000),
  integer(input.b,'first positive denominator',1,10000),
  integer(input.c,'second numerator',-10000,10000),
  integer(input.d,'second positive denominator',1,10000),
 ];
}
function compare(input){
 const [a,b,c,d]=fractionInputs(input),ad=a*d,bc=b*c,den=b*d,difference=ad-bc;
 const relation=difference<0n?'<':difference>0n?'>':'=';
 return {frames:[
  {title:'Choose a positive common denominator',detail:`Both denominators are positive. Multiplying each fraction by ${den} preserves their order.`,cells:[]},
  {title:'Compare the cross-products',detail:`${a} × ${d} = ${ad}; ${c} × ${b} = ${bc}. Their signed difference is ${difference}.`,cells:[],
   headers:['Fraction','Equivalent numerator','Common denominator'],rows:[[`${a}/${b}`,String(ad),String(den)],[`${c}/${d}`,String(bc),String(den)]],rowIds:['first','second']},
  {title:'Interpret the sign',detail:`${a}/${b} ${relation} ${c}/${d}, because the denominator is positive. The signed cross-product difference is not the fraction difference itself; the latter is ${text(difference,den)}.`,cells:[{label:'Cross-product difference',value:String(difference),active:true}]},
 ],result:Number(difference)};
}
function add(input){
 const [a,b,c,d]=fractionInputs(input),target=integer(input.target,'requested positive common denominator',1,100000000);
 if(target%b!==0n||target%d!==0n)throw Error('The requested denominator must be a positive common multiple of both original denominators.');
 const left=a*(target/b),right=c*(target/d),numerator=left+right;
 return {frames:[
  {title:'Check the requested denominator',detail:`${target} is divisible by both ${b} and ${d}. Multiply each numerator by the same factor as its denominator.`,cells:[],
    headers:['Fraction','Scale factor','Equivalent fraction'],rows:[[`${a}/${b}`,String(target/b),`${left}/${target}`],[`${c}/${d}`,String(target/d),`${right}/${target}`]],rowIds:['first','second']},
  {title:'Combine like-sized parts',detail:`${left} + (${right}) = ${numerator}; keep the common denominator ${target} unchanged.`,cells:[{label:'Requested numerator',value:String(numerator),active:true},{label:'Common denominator',value:String(target)}]},
  {title:'Check the exact value',detail:`${numerator}/${target} = ${text(numerator,target)} when reduced. Report the numerator over the requested denominator, not the reduced numerator.`,cells:[]},
 ],result:Number(numerator)};
}
export const rationalQuantityModels={
 fractionOfRemaining:successiveRemaining,
 singleRepeatingDigit:input=>recurring(input,1),
 twoRepeatingDigits:input=>recurring(input,2),
 fractionCrossProduct:compare,
 addWithCommonDenominator:add,
};
