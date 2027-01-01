import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab} from './engines.mjs';

test('the authored generator suspends after each yield and returns the exact values',()=>{
 const out=runLab('pythonGenerator',{mode:'generator',values:'4,7',requests:'2'});
 assert.deepEqual(out.result,{mode:'generator',requested:2,yielded:[4,7],stopIteration:false,retainedListItems:0});
 assert.match(out.frames[0].detail,/body has not run/);
 assert.match(out.frames[1].detail,/yield 4/);
 assert.match(out.frames[2].detail,/yield 7/);
 assert.equal(out.frames[2].rows[0][3],'suspended at yield');
});

test('requests after exhaustion repeatedly signal StopIteration without restarting',()=>{
 const out=runLab('pythonGenerator',{mode:'generator',values:'4,7',requests:'5'});
 assert.deepEqual(out.result,{mode:'generator',requested:5,yielded:[4,7],stopIteration:true,retainedListItems:0});
 assert.equal(out.frames.filter(frame=>frame.rows?.[0]?.[0]==='StopIteration').length,3);
 assert.ok(out.frames.slice(3,6).every(frame=>frame.rows?.[0]?.[3]==='exhausted'));
});

test('list mode materializes before any request and retains all source items',()=>{
 const out=runLab('pythonGenerator',{mode:'list',values:'4,7',requests:'1'});
 assert.equal(out.frames[0].rows[0][2],2);
 assert.deepEqual(out.result,{mode:'list',requested:1,yielded:[4],stopIteration:false,retainedListItems:2});
});

test('yield results agree with an independent bounded iterator oracle',()=>{
 for(let length=0;length<=6;length++){
  const values=Array.from({length},(_,i)=>i%2?-i:i+3),source=values.join(',');
  for(let requests=0;requests<=9;requests++)for(const mode of ['generator','list']){
   const out=runLab('pythonGenerator',{mode,values:source,requests:String(requests)});
   assert.deepEqual(out.result.yielded,values.slice(0,requests));
   assert.equal(out.result.stopIteration,requests>values.length);
   assert.equal(out.result.retainedListItems,mode==='list'?length:0);
   assert.ok(out.frames.length<=66);
  }
 }
});
