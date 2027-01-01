import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab} from './engines.mjs';

const baseline={sources:'main.c,util.c',caller:'main.c',header:'util.h',declarations:'twice',calls:'twice',definitions:'twice@util.c'};

test('preprocessing, separate compilation and linking resolve the declared external call',()=>{
  const run=runLab('translationUnits',baseline);
  assert.equal(run.result,'links successfully');
  assert.equal(run.frames.length,4);
  assert.deepEqual(run.frames.at(1).rows,[['util.h','twice']]);
  assert.deepEqual(run.frames.at(2).rows,[
    ['main.c','util.h declarations expanded','Object file produced'],
    ['util.c','Preprocessed independently','Object file produced'],
  ]);
  assert.deepEqual(run.frames.at(3).rows,[['twice','util.c','Definition']]);
});

test('a definition in another object cannot replace a missing visible declaration',()=>{
  const run=runLab('translationUnits',{...baseline,declarations:''});
  assert.equal(run.result,'compile error');
  assert.match(run.frames.at(-1).detail,/cannot repair this compile-time error/);
});

test('separates compile success from an unresolved link symbol',()=>{
  const run=runLab('translationUnits',{...baseline,definitions:''});
  assert.equal(run.result,'unresolved symbol');
  assert.deepEqual(run.frames.at(-1).rows,[['twice','util.h','Declaration only']]);
});

test('rejects duplicate external definitions at link time',()=>{
  const run=runLab('translationUnits',{...baseline,definitions:'twice@util.c,twice@main.c'});
  assert.equal(run.result,'duplicate definitions');
  assert.match(run.frames.at(-1).detail,/multiple external definitions/);
});

test('rejects unsafe or internally inconsistent source inputs',()=>{
  assert.throws(()=>runLab('translationUnits',{...baseline,sources:'main.c,../util.c'}),/source files/);
  assert.throws(()=>runLab('translationUnits',{...baseline,definitions:'twice@missing.c'}),/listed \.c source file/);
  assert.throws(()=>runLab('translationUnits',{...baseline,header:'util.txt'}),/header filename/);
});