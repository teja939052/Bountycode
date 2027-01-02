import assert from 'node:assert/strict';
import test from 'node:test';
import {runLab} from './engines.mjs';
const run=(name,a,target)=>runLab(name,{values:a.join(','),target:String(target)});
test('first occurrence uses lower bound, not any equal midpoint, with duplicate and missing values',()=>{
 for(let n=0;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const v=m%3;m=Math.floor(m/3);return v-1}).sort((a,b)=>a-b);
  for(let target=-2;target<=2;target++){
   const result=run('firstOccurrenceComparison',a,target);
   assert.equal(result.result,a.indexOf(target));
   const comparison=result.frames.find(f=>f.title==='Compare answers and operations');
   assert.equal(comparison.rows[0][1],comparison.rows[1][1]);
   for(const frame of result.frames.filter(f=>f.stage==='Optimized: half-open invariant')){
    const [l,r]=frame.rows.slice(0,2).map(row=>row[1]);
    assert.ok(a.slice(0,l).every(x=>x<target));assert.ok(a.slice(r).every(x=>x>=target));
   }
  }
 }
 assert.throws(()=>run('firstOccurrenceComparison',[2,1],1));
});
test('worst-case time curves agree with enumerated sorted distinct inputs for sizes 0 through 32',()=>{
 const charts=run('firstOccurrenceComparison',[1,2,2,2,6],2).frames.filter(f=>f.visual).map(f=>f.visual);
 const [worst,cases]=charts;
 assert.equal(worst.kind,'analytical_growth');assert.equal(worst.focus,5);
 for(let n=0;n<=32;n++){
  const a=Array.from({length:n},(_,i)=>i*2),counts=[];
  for(let target=-1;target<=2*n;target++){
   const f=run('firstOccurrenceComparison',a,target).frames.find(f=>f.title==='Compare answers and operations');
   counts.push(f.rows.map(row=>row[2]));
  }
  for(let method=0;method<2;method++)assert.equal(worst.series[method].points[n].value,Math.max(...counts.map(c=>c[method])));
  if(n){
   const successful=counts.filter((_,i)=>a.includes(i-1)).map(c=>c[0]);
   assert.equal(cases.series[0].points[n-1].value,Math.min(...successful));
   assert.equal(cases.series[1].points[n-1].value,successful.reduce((a,b)=>a+b,0)/n);
   assert.equal(cases.series[2].points[n-1].value,Math.max(...successful));
  }
 }
});
test('recursive and iterative search match first occurrence and track peak depth with base frame',()=>{
 for(let n=0;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const v=m%3;m=Math.floor(m/3);return v-1});
  for(let target=-2;target<=2;target++){
   const expected=a.indexOf(target),result=run('recursiveSearchComparison',a,target);
   assert.equal(result.result,expected);
   const compare=result.frames.find(f=>f.title==='Compare iterative and recursive search');
   const count=expected<0?n:expected+1,depth=expected<0?n+1:expected+1;
   assert.deepEqual(compare.rows,[['Iterative',count,1],['Recursive',count,depth]]);
   assert.equal(result.frames.filter(f=>f.title.startsWith('Call search')).length,depth);
   assert.equal(result.frames.filter(f=>f.title.startsWith('Return from')).at(-1).rows.length,0);
  }
 }
 const visual=run('recursiveSearchComparison',Array(32).fill(0),1).frames.at(-1).visual;
 assert.equal(visual.series[0].points[32].value,1);assert.equal(visual.series[1].points[32].value,33);
});
