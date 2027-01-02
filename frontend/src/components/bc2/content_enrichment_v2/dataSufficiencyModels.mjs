// Exact rational two-variable data sufficiency. Determine the REQUESTED
// expression, not merely whether the full assignment is unique. Formative only.
import {reduceRatio,ratioText} from './rationalMath.mjs';
function equation(raw,label){
 if(typeof raw!=='string')throw Error(`Enter ${label} as a,b,c for ax + by = c.`);
 const parts=raw.split(',').map(s=>s.trim());
 if(parts.length!==3||parts.some(s=>! /^[+-]?\d+$/.test(s)))throw Error(`Enter ${label} as three whole integers a,b,c.`);
 const [a,b,c]=parts.map(Number);
 if(![a,b,c].every(Number.isSafeInteger)||Math.abs(a)>20||Math.abs(b)>20||Math.abs(c)>1000)throw Error('Coefficients must be −20–20 and the right side −1000–1000.');
 return [BigInt(a),BigInt(b),BigInt(c)];
}
function q(n,d=1n){return d<0n?reduceRatio(-n,-d):reduceRatio(n,d);}
const plus=([a,b],[c,d])=>q(a*d+b*c,b*d);
const mul=([a,b],[c,d])=>q(a*c,b*d);
const text=v=>ratioText(...v);
const equationText=([a,b,c])=>`${a}x + (${b})y = ${c}`;
function targetValue([x,y],target){
 return target==='x'?x:target==='y'?y:target==='sum'?plus(x,y):mul(x,y);
}
function assess(rows,target){
 if(rows.some(([a,b,c])=>a===0n&&b===0n&&c!==0n))return {status:'inconsistent',reason:'A statement asserts 0 = a nonzero constant.',witnesses:[]};
 const nonzero=rows.filter(([a,b])=>a!==0n||b!==0n);
 if(!nonzero.length){
   return {status:'insufficient',reason:'No nontrivial equation restricts these rational variables.',witnesses:[[q(0n),q(0n)],[q(1n),q(1n)]]};
 }
 const [a,b,c]=nonzero[0];
 if(nonzero.length===2){
   const [d,e,f]=nonzero[1],det=a*e-b*d;
   if(det!==0n){
     const pair=[q(c*e-b*f,det),q(a*f-c*d,det)];
     return {status:'sufficient',reason:`Independent equations have nonzero determinant ${det}; the pair is unique.`,witnesses:[pair]};
   }
   if(a*f!==d*c||b*f!==e*c)return {status:'inconsistent',reason:'The left-side coefficients are proportional but the right-side constants are incompatible.',witnesses:[]};
 }
 // A consistent rank-one system equals its first nonzero equation. Parametrize
 // every rational solution: base + t*(b,-a), t rational.
 const base=a!==0n?[q(c,a),q(0n)]:[q(0n),q(c,b)];
 const direction=[q(b),q(-a)];
 const at=t=>base.map((v,i)=>plus(v,mul(direction[i],q(t))));
 const witnesses=[at(0n),at(1n),at(-1n)];
 const start=targetValue(witnesses[0],target);
 // The target is a polynomial in t of degree <= 2; agreement at -1,0,1
 // proves the polynomial constant (not merely sampled consistency).
 const different=witnesses.slice(1).find(w=>text(targetValue(w,target))!==text(start));
 const prefix=nonzero.length===2?'The equations are redundant. ':'One nontrivial equation constrains two variables. ';
 return different
   ?{status:'insufficient',reason:prefix+'Two valid rational assignments give different target values.',witnesses:[witnesses[0],different]}
   :{status:'sufficient',reason:prefix+'The requested expression is constant along the entire solution line, even though the pair is not unique.',witnesses:[witnesses[0],witnesses[1]]};
}
const targets={x:'x',y:'y',sum:'x + y',product:'x × y'};
export const dataSufficiencyModels={
  exactStatementSufficiency(input){
    const first=equation(input.first,'Statement I'),second=equation(input.second,'Statement II');
    if(!Object.hasOwn(targets,input.target))throw Error('Choose target x, y, sum or product.');
    const target=input.target,groups=[['I only',[first]],['II only',[second]],['I and II',[first,second]]];
    const assessed=groups.map(([label,rows])=>({label,rows,...assess(rows,target)}));
    const result=assessed.map(a=>a.status);
    const frames=[{
      title:'Identify the requested expression and domain',detail:`Find ${targets[target]} over rational numbers. Test each statement alone, then both; a unique pair is not always required.`,cells:[{label:'Requested expression',value:targets[target],active:true}],
      headers:['Statement','Equation'],rows:[['I',equationText(first)],['II',equationText(second)]],rowIds:['I','II'],stage:'givens',
    }];
    for(const state of assessed){
      frames.push({
        title:`Test ${state.label}`,detail:state.reason,cells:[{label:'Sufficiency',value:state.status,active:true}],
        headers:['Witness','x','y',targets[target]],rows:state.witnesses.map((w,i)=>[`Model ${i+1}`,text(w[0]),text(w[1]),text(targetValue(w,target))]),
        rowIds:state.witnesses.map((_,i)=>String(i+1)),stage:'witnesses',
      });
    }
    frames.push({
      title:'Compare the sufficiency of the statements',detail:'A sufficient consistent set fixes the requested value. Inconsistent information supplies no valid assignment; insufficiency is established by concrete counterexamples, not by counting equations.',
      cells:[],headers:['Information','Status','Determined value (if sufficient)'],
      rows:assessed.map(a=>[a.label,a.status,a.status==='sufficient'?text(targetValue(a.witnesses[0],target)):'—']),
      rowIds:groups.map((_,i)=>String(i)),stage:'comparison',
    });
    return {frames,result};
  },
};
