import assert from "node:assert/strict";
import test from "node:test";
import {runLab} from "./engines.mjs";
test("positional traces agree with independent base conversion",()=>{
  for(const [engine,base] of [["decimalNotation",10],["binaryNotation",2],["hexadecimalNotation",16]]){
    for(const n of [0,1,7,11,47,127,255]){
      const digits=n.toString(base);
      const run=runLab(engine,{digits});
      assert.equal(run.result,n);
      assert.equal(run.frames.length,digits.length);
      assert.equal(Number(run.frames.at(-1).cells.find(cell=>cell.label==="Running decimal value").value),n);
    }
  }
  assert.equal(runLab("hexadecimalNotation",{digits:"0xffffffff"}).result,4294967295);
  assert.equal(runLab("binaryNotation",{digits:"0b00011"}).result,3);
});
test("UTF-8 sequences match explicit byte vectors and Node Buffer",()=>{
  for(const [text,expected] of [["",[]],["A",[65]],["é",[195,169]],["😀",[240,159,152,128]],["Aé😀",[65,195,169,240,159,152,128]],["e\u0301",[101,204,129]]]){
    const run=runLab("utf8Encoding",{text});
    assert.deepEqual(run.bytes,expected);
    assert.deepEqual(run.bytes,Array.from(Buffer.from(text,"utf8")));
    assert.equal(run.result,Buffer.byteLength(text,"utf8"));
  }
  assert.equal(runLab("utf8Encoding",{text:"😀"}).frames[0].cells.find(cell=>cell.label==="UTF-16 code units").value,"2");
});
test("unsupported digits, long inputs and unpaired surrogates fail explicitly",()=>{
  for(const [engine,input] of [
    ["binaryNotation",{digits:"102"}],["decimalNotation",{digits:"1A"}],
    ["hexadecimalNotation",{digits:"0x"}],["decimalNotation",{digits:"123456789"}],
    ["hexadecimalNotation",{digits:"G"}],["utf8Encoding",{text:"A".repeat(17)}],
    ["utf8Encoding",{text:"\uD800"}],
  ])assert.throws(()=>runLab(engine,input));
});
