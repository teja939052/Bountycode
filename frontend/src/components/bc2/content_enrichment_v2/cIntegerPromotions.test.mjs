import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab} from './engines.mjs';

test('small unsigned-char operands promote to int before the addition',()=>{
  const trace=runLab('cIntegerPromotions',{a:'250',b:'10',destination:'int'});
  assert.deepEqual(trace.result,{a:250,b:10,promotedType:'int',sum:260,destinationType:'int',stored:260});
  assert.deepEqual(trace.frames.map(frame=>frame.stage),['declaration','promotion','conversion']);
  assert.deepEqual(trace.frames[1].rows,[['250 + 10','int',260]]);
});

test('assignment to unsigned char applies modulo 256 after promotion',()=>{
  const trace=runLab('cIntegerPromotions',{a:'250',b:'10',destination:'unsigned char'});
  assert.equal(trace.result.sum,260);
  assert.equal(trace.result.stored,4);
  assert.match(trace.frames[2].detail,/modulo 256/);
});

test('matches an independent modulo oracle across boundary operand pairs',()=>{
  for(const a of [0,1,127,128,250,254,255])for(const b of [0,1,127,128,250,254,255]){
    const promoted=a+b;
    const intResult=runLab('cIntegerPromotions',{a:String(a),b:String(b),destination:'int'}).result;
    const charResult=runLab('cIntegerPromotions',{a:String(a),b:String(b),destination:'unsigned char'}).result;
    assert.equal(intResult.sum,promoted);
    assert.equal(intResult.stored,promoted);
    assert.equal(charResult.sum,promoted);
    assert.equal(charResult.stored,promoted%256);
  }
});

test('rejects out-of-range or non-integral source values and unknown destinations',()=>{
  assert.throws(()=>runLab('cIntegerPromotions',{a:'-1',b:'1',destination:'int'}),/0 to 255/);
  assert.throws(()=>runLab('cIntegerPromotions',{a:'1.5',b:'1',destination:'int'}),/whole number/);
  assert.throws(()=>runLab('cIntegerPromotions',{a:'1',b:'1',destination:'unsigned short'}),/Choose int or unsigned char/);
});
