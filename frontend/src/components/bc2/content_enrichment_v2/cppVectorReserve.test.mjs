import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {runLab} from './engines.mjs';
const available=spawnSync('g++',['--version']).status===0;
test('reserve example agrees with actual C++ capacity behavior',{skip:!available},()=>{
 const dir=mkdtempSync(join(tmpdir(),'bounty-reserve-'));
 try {
  for(const request of ['equal','exceed']){
   const model=runLab('cppVectorReserve',{request});
   const source=model.source.replace('#include <vector>','#include <vector>\n#include <iostream>').replace('  // Reacquire after reallocation; never use an invalidated iterator.','  std::cout << (v.capacity() > old_capacity);').replace('  auto it = v.begin();','  auto it = v.begin();\n  auto old_capacity = v.capacity();');
   const file=join(dir,'main.cpp'),binary=join(dir,'demo');writeFileSync(file,source);
   const compile=spawnSync('g++',['-std=c++17',file,'-o',binary],{encoding:'utf8',timeout:10000});assert.equal(compile.status,0,compile.stderr);
   const execution=spawnSync(binary,[],{encoding:'utf8',timeout:5000});assert.equal(execution.status,0,execution.stderr);
   assert.equal(execution.stdout.trim(),request==='exceed'?'1':'0');
   assert.equal(model.result,request==='exceed'?'invalidated':'valid');
  }
 } finally {rmSync(dir,{recursive:true,force:true})}
});
