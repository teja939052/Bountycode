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

test('Python alias and shallow-copy contrast matches native list output',{skip:!nativePython},()=>{
 for(const mode of ['alias','copy'])for(const [initial,append] of [[1,2],[-5,0],[8,8]]){
  const r=runLab('pythonNames',{initial,append,mode});
  assert.deepEqual(r.result,python(r.source));
  assert.equal(r.frames[1].rows[1][1],mode==='alias'?'A':'B');
 }
});

test('Java String content equality and hash collisions match native HashMap lookup',{skip:!nativeJava},()=>{
 const dir=mkdtempSync(join(tmpdir(),'bounty-java-hash-'));
 try{
  for(const [insert,lookup,value] of [['id','id',7],['Aa','BB',8],['id','other',4],['negative_hash_key','negative_hash_key',-5]]){
   const r=runLab('javaHashLookup',{insert,lookup,value}),file=join(dir,'Main.java');
   writeFileSync(file,r.source);
   const native=spawnSync('java',[file],{encoding:'utf8',timeout:15000});
   assert.equal(native.status,0,native.stderr);
   assert.equal(r.result,native.stdout.trim()==='null'?null:Number(native.stdout.trim()));
   const hashSource=r.source.replace('System.out.println(m.get(new String("'+lookup+'")));',`System.out.println("${insert}".hashCode()+","+"${lookup}".hashCode());`);
   writeFileSync(file,hashSource);
   const hashes=spawnSync('java',[file],{encoding:'utf8',timeout:15000});
   assert.equal(hashes.status,0,hashes.stderr);
   assert.deepEqual(r.frames[2].rows.map(row=>row[2]),hashes.stdout.trim().split(',').map(Number));
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});

test('Java toolchain models source, bytecode and runtime-only failure honestly',()=>{
 const jdk=runLab('javaToolchain',{className:'Hello',toolchain:'jdk'});
 assert.equal(jdk.result,'launched');
 assert.match(jdk.source,/javac Hello\.java\njava Hello/);
 assert.equal(jdk.frames[1].cells.find(c=>c.label==='bytecode').value,'Hello.class');
 const runtime=runLab('javaToolchain',{className:'Hello',toolchain:'runtime'});
 assert.equal(runtime.result,'not launched');
 assert.equal(runtime.frames[1].cells.find(c=>c.label==='bytecode').value,'not produced');
 assert.throws(()=>runLab('javaToolchain',{className:'X;rm',toolchain:'jdk'}),/class name/);
});

test('report decomposition validates inputs and keeps formatting independent from calculation',()=>{
 for(const style of ['plain','labeled']){
  const r=runLab('reportDecomposition',{values:'4,-6,2',style});
  assert.equal(r.result,0);
  assert.equal(r.frames[2].cells.find(c=>c.label==='report').value,style==='plain'?'0':'Total: 0');
 }
 assert.throws(()=>runLab('reportDecomposition',{values:'1,,3',style:'plain'}),/whole numbers/);
 assert.throws(()=>runLab('reportDecomposition',{values:'1001',style:'plain'}),/whole number/);
});

test('prefix invariant holds before every iteration, including negative and empty prefixes',()=>{
 for(const values of [[3,5,2],[-4,7,-2],[0]]){
  for(let next=1;next<=values.length+1;next++){
   const r=runLab('prefixInvariant',{values:values.join(','),next});
   assert.equal(r.result,values.slice(0,next-1).reduce((a,b)=>a+b,0));
   assert.equal(Number(r.frames[next-1].cells.find(c=>c.label==='total').value),r.result);
  }
 }
 assert.throws(()=>runLab('prefixInvariant',{values:'1,2',next:4}),/whole number/);
});

test('cumulative ACK advances only when the missing prefix arrives',()=>{
 const inOrder=runLab('tcpCumulativeAck',{arrival:'in_order'});
 assert.equal(inOrder.result,200);
 assert.equal(inOrder.frames[1].cells.find(c=>c.label==='next_expected').value,'200');
 const gap=runLab('tcpCumulativeAck',{arrival:'gap_first'});
 assert.equal(gap.result,100);
 assert.equal(gap.frames[1].cells.find(c=>c.label==='next_expected').value,'100');
 assert.equal(gap.frames[2].cells.find(c=>c.label==='next_expected').value,'200');
 assert.match(gap.frames.at(-1).detail,/does not prove application processing/);
 assert.throws(()=>runLab('tcpCumulativeAck',{arrival:'unknown'}),/in_order or gap_first/);
});

test('direction model distinguishes displacement coordinates from total distance',()=>{
 for(const [east,north,west] of [[3,4,3],[0,0,4],[8,6,2],[0,0,0]]){
  const result=runLab('directionDisplacement',{east,north,west});
  assert.deepEqual(result.result,[east-west,north]);
  assert.equal(result.frames.at(-1).cells.find(c=>c.label==='distance').value,String(east+north+west));
  assert.deepEqual(result.frames.at(-1).coordinate,{x:east-west,y:north});
 }
 assert.throws(()=>runLab('directionDisplacement',{east:-1,north:4,west:3}),/whole number/);
});
