import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runLab} from './engines.mjs';

const nativePython=spawnSync('python3',['--version']).status===0;
const nativeJava=spawnSync('java',['-version']).status===0;
function python(source){const r=spawnSync('python3',['-c',source],{encoding:'utf8',timeout:5000});assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout.trim().split('\n').at(-1));}
test('comprehension matches its Python source for empty, even, odd, and unfiltered inputs',{skip:!nativePython},()=>{
 for(const stop of [0,1,5,12,32])for(const filter of ['even','odd','all']){
  const r=runLab('pythonComprehension',{stop,filter});
  assert.deepEqual(r.result,python(r.source));
  assert.ok(r.frames.every(f=>f.source_line<=r.source.split('\n').length));
 }
 assert.deepEqual(runLab('pythonComprehension',{stop:5,filter:'even'}).result,[0,4,16]);
});
test('shared and fresh default lists agree with the actual Python source',{skip:!nativePython},()=>{
 for(const values of ['1,2','7','1,-3,4,4'])for(const mode of ['shared','fresh']){
  const r=runLab('pythonDefaultList',{mode,values});
  assert.deepEqual(r.result,python(r.source));
  assert.equal(r.frames.at(-1).title,'Print call '+values.split(',').length);
 }
});
test('Java mutation and reassignment agree with the caller output',{skip:!nativeJava},()=>{
 const dir=mkdtempSync(join(tmpdir(),'bounty-java-reference-'));
 try{
  for(const input of [{initial:1,mutation:9,replacement:5},{initial:-2,mutation:0,replacement:100}]){
   const r=runLab('javaPassByValue',input),file=join(dir,'Main.java');
   writeFileSync(file,r.source);
   const native=spawnSync('java',[file],{encoding:'utf8',timeout:15000});
   assert.equal(native.status,0,native.stderr);
   assert.equal(r.result,Number(native.stdout.trim()));
   assert.deepEqual(r.frames[3].rows,[['x','A',input.mutation],['a','B',input.replacement]]);
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
test('rejects invalid bounds before model creation',()=>{
 assert.throws(()=>runLab('pythonComprehension',{stop:33,filter:'even'}),/0 to 32/);
 assert.throws(()=>runLab('pythonDefaultList',{mode:'fresh',values:''}),/Enter Call value/);
 assert.throws(()=>runLab('javaPassByValue',{initial:1,mutation:2,replacement:'oops'}),/whole number/);
});
