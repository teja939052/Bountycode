import assert from "node:assert/strict";
import test from "node:test";
import {runLab} from "./engines.mjs";

test("binary decision trees include the empty path and undo to the root",()=>{
  for(let depth=0;depth<=5;depth++){
    const run=runLab("decisionTree",{depth});
    assert.equal(run.result,2**depth);
    assert.equal(run.frames.filter(frame=>frame.title==="Complete leaf").length,run.result);
    assert.equal(run.frames.at(-1).cells.find(cell=>cell.label==="Path").value,"empty");
  }
});

test("subset recursion copies each result and restores the empty selection",()=>{
  for(const values of ["","1","1,1","1,2,3,4,5"]){
    const run=runLab("subsetTree",{values});
    assert.equal(run.result,2**(values?values.split(",").length:0));
    assert.equal(run.frames.filter(frame=>frame.title==="Record subset").length,run.result);
    assert.equal(run.frames.at(-1).cells.find(cell=>cell.label=== (values?"Selected":"Subset")).value,"[]");
  }
});

test("combination enumeration agrees with independent coin-change dynamic programming",()=>{
  for(const values of [[2,3,6,7],[1,2,3],[2,4]]){
    for(let target=0;target<=12;target++){
      const ways=Array(target+1).fill(0);ways[0]=1;
      for(const value of values)for(let sum=value;sum<=target;sum++)ways[sum]+=ways[sum-value];
      assert.equal(runLab("combinationTree",{values:values.join(","),target}).result,ways[target]);
    }
  }
});

test("queens trace agrees with independently enumerated column permutations",()=>{
  for(let size=1;size<=5;size++){
    let count=0;
    function permutations(prefix){
      if(prefix.length===size){
        const safe=prefix.every((col,row)=>prefix.every((otherCol,otherRow)=>row===otherRow||Math.abs(col-otherCol)!==Math.abs(row-otherRow)));
        if(safe)count++;
        return;
      }
      for(let col=0;col<size;col++)if(!prefix.includes(col))permutations([...prefix,col]);
    }
    permutations([]);
    const run=runLab("queenTree",{size});
    assert.equal(run.result,count);
    assert.equal(run.frames.filter(frame=>frame.title==="Record solution").length,count);
    assert.ok(run.frames.at(-1).board.rows.every(row=>row.every(cell=>cell==="·")));
  }
});

test("word paths use orthogonal adjacency and never reuse a cell",()=>{
  for(const [board,word,count] of [["AB/CA","ABA",2],["AB","ABA",0],["A","A",1],["AB/CD","AD",0],["AB/CD","XYZ",0],["😀A","😀A",1]]){
    const run=runLab("wordTree",{board,word});
    assert.equal(run.result,count);
    assert.equal(run.frames.filter(frame=>frame.title==="Record path").length,count);
    assert.deepEqual(run.frames.at(-1).board.path,[]);
    for(const frame of run.frames){
      assert.equal(new Set(frame.board.path.map(cell=>cell.join(","))).size,frame.board.path.length);
    }
  }
});

test("invalid and excessive inputs fail before producing an exposed trace",()=>{
  for(const [engine,input] of [
    ["decisionTree",{depth:-1}],["decisionTree",{depth:6}],
    ["subsetTree",{values:"1,2,3,4,5,6"}],
    ["combinationTree",{values:"0,1",target:7}],["combinationTree",{values:"1,1",target:2}],
    ["queenTree",{size:0}],["queenTree",{size:6}],
    ["wordTree",{board:"AB/C",word:"A"}],["wordTree",{board:"AA/AA",word:""}],
  ])assert.throws(()=>runLab(engine,input));
});
