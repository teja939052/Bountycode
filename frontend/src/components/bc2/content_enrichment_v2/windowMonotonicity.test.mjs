import assert from 'node:assert/strict';
import test from 'node:test';
import {runLab} from './engines.mjs';

const run=(a,k)=>runLab('signedWindowComparison',{values:a.join(','),k:String(k)});
function brute(a,k){
 let best=0;
 for(let i=0;i<a.length;i++)for(let j=i;j<a.length;j++){
  if(a.slice(i,j+1).reduce((s,x)=>s+x,0)<=k)best=Math.max(best,j-i+1);
 }
 return best;
}
test('monotonic rule is correct for every short nonnegative input, including zero limits',()=>{
 for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;
  const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x});
  for(let k=-1;k<=5;k++)assert.deepEqual(run(a,k).result,[brute(a,k),brute(a,k)]);
 }
});
test('signed exhaustive comparator agrees with independent enumeration for short signed inputs',()=>{
 for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;
  const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
  for(let k=-2;k<=3;k++)assert.equal(run(a,k).result[1],brute(a,k));
 }
});
test('discarded start is visible at the first actual violation and counts are model operations',()=>{
 const result=run([5,-4],2);
 assert.deepEqual(result.result,[1,2]);
 const discard=result.frames.find(f=>f.title==='Discard left');
 assert.deepEqual(discard.cells.filter(c=>c.active),[]);
 assert.match(discard.detail,/not guaranteed safe/);
 assert.match(result.frames.find(f=>f.title==='Expand right'&&f.detail.includes('a[1]')).detail,/Expansion decreased/);
 const divergence=result.frames.find(f=>f.title==='Compare through index 1');
 assert.match(divergence.detail,/missed a valid range/);
 assert.deepEqual(result.frames.at(-1).rows,[['Nonnegative-only rule',1,3],['Exhaustive signed search',2,3]]);
 assert.match(result.frames.at(-1).detail,/not timings/);
});
test('count bounds and immutable active ranges hold at maximum input size',()=>{
 for(const a of [Array(32).fill(0),Array(32).fill(1),Array(32).fill(-1)]){
  for(const k of [-1,0,32]){
   const result=run(a,k),last=result.frames.at(-1);
   assert.equal(last.rows[1][2],528);
   assert.ok(last.rows[0][2]>=32&&last.rows[0][2]<=64);
   assert.ok(result.frames.length<100);
   for(const frame of result.frames)assert.deepEqual(frame.cells.map(c=>c.value),a);
  }
 }
});
