import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab} from './engines.mjs';
const input=(a,k)=>({values:a.join(','),k:String(k)});
const ranges=a=>a.flatMap((_,i)=>a.slice(i).map((_,offset)=>a.slice(i,i+offset+1)));
test('minimum rolling sum has exact earliest/latest tie rules on signed arrays',()=>{
 for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
  for(let k=1;k<=n;k++){
   const sums=Array.from({length:n-k+1},(_,i)=>a.slice(i,i+k).reduce((s,x)=>s+x,0)),best=Math.min(...sums);
   for(const tie of ['earliest','latest']){
    const run=runLab('minimumFixedWindow',{...input(a,k),tie});
    assert.deepEqual(run.result,[tie==='earliest'?sums.indexOf(best):sums.lastIndexOf(best),best]);
   }
  }
 }
 assert.throws(()=>runLab('minimumFixedWindow',{...input([1],1),tie:'unknown'}));
});
test('at most and exact odd counts agree with enumeration, including signed values and zero',()=>{
 for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
  for(let k=0;k<=n;k++){
   const counts=ranges(a).map(s=>s.filter(x=>Math.abs(x)%2===1).length);
   assert.deepEqual(runLab('oddWindowCounts',input(a,k)).result,[counts.filter(x=>x<=k).length,counts.filter(x=>x===k).length]);
  }
 }
});
test('last-position counting generalizes to exactly the declared three or four symbols',()=>{
 for(const size of [3,4])for(let n=1;n<=5;n++)for(let mask=0;mask<size**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const x=m%size;m=Math.floor(m/size);return x});
  const result=runLab('requiredSymbolsWindow',{values:a.join(','),size:String(size)});
  assert.equal(result.result,ranges(a).filter(x=>new Set(x).size===size).length);
 }
 assert.throws(()=>runLab('requiredSymbolsWindow',{values:'0,1,4',size:'4'}));
 assert.throws(()=>runLab('requiredSymbolsWindow',{values:'0,1,2',size:'2'}));
});
test('binary flip window returns the maximum length and exact earliest zero indices',()=>{
 for(let n=1;n<=6;n++)for(let mask=0;mask<2**n;mask++){
  const a=Array.from({length:n},(_,i)=>(mask>>i)&1);
  for(let k=0;k<=n;k++){
   let start=0,best=0;
   for(let i=0;i<n;i++)for(let j=i;j<n;j++)if(a.slice(i,j+1).filter(x=>x===0).length<=k&&j-i+1>best){best=j-i+1;start=i;}
   const result=runLab('binaryFlipWindow',input(a,k)),range=Array.from({length:best},(_,i)=>start+i),flips=range.filter(i=>a[i]===0);
   assert.equal(result.result,best);
   assert.deepEqual(result.frames.at(-1).cells.filter(c=>c.active).map(c=>Number(c.label)),range);
   assert.deepEqual(result.frames.at(-1).rows,[['Length',best],['Flip indices',flips.length?flips.join(', '):'None']]);
  }
 }
 assert.throws(()=>runLab('binaryFlipWindow',input([1,2],1)));
});
test('source examples keep stable outcomes and bounded frame counts',()=>{
 assert.deepEqual(runLab('minimumFixedWindow',{...input([3,1,2,1,4],2),tie:'earliest'}).result,[1,3]);
 assert.deepEqual(runLab('oddWindowCounts',input([1,2,1],1)).result,[5,4]);
 assert.equal(runLab('requiredSymbolsWindow',{values:'0,1,2,0',size:'3'}).result,3);
 assert.equal(runLab('binaryFlipWindow',input([1,0,1,1,0,1],1)).result,4);
 assert.ok(runLab('oddWindowCounts',input(Array(32).fill(1),0)).frames.length<600);
});
