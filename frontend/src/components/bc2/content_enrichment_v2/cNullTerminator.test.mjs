import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {runLab} from './engines.mjs';
const compiler=spawnSync('gcc',['--version']).status===0;
test('modeled string and array sizes match native C', {skip:!compiler},()=>{
 const dir=mkdtempSync(join(tmpdir(),'bounty-c-string-'));
 try {
  for(const input of [{before:'ab',after:'c'},{before:'',after:'abc'},{before:'abc',after:''}]){
   const result=runLab('cNullTerminator',input),src=join(dir,'main.c'),bin=join(dir,'demo');
   writeFileSync(src,'#include <stdio.h>\n#include <string.h>\nint main(void){\n'+result.source+'\nreturn 0;\n}');
   const compile=spawnSync('gcc',['-std=c11','-Wall','-Werror',src,'-o',bin],{encoding:'utf8',timeout:10000});assert.equal(compile.status,0,compile.stderr);
   const actual=spawnSync(bin,[],{encoding:'utf8',timeout:5000});assert.equal(actual.status,0,actual.stderr);
   assert.deepEqual(actual.stdout.trim().split(' ').map(Number),result.result);
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
