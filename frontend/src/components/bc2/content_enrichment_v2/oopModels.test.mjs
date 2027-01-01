import {test} from "node:test";
import assert from "node:assert/strict";
import {runLab} from "./engines.mjs";
import {mkdtempSync,writeFileSync,rmSync,rmdirSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
const read=(frame,label)=>frame.cells.find(cell=>cell.label===label)?.value;

test("object models match independent objects and reference-selected receiver mutations",()=>{
  class Account {constructor(balance){this.balance=balance;} deposit(amount){this.balance+=amount;}}
  for(const a of [0,10,1000])for(const b of [0,20,1000])for(const amount of [0,5,1000])for(const receiver of ["a","b"]){
    const first=new Account(a),second=new Account(b),target=receiver==="a"?first:second;
    target.deposit(amount);
    const result=runLab("instanceReceiver",{a,b,amount,receiver});
    assert.equal(result.result,`${first.balance},${second.balance}`);
    assert.equal(read(result.frames[0],"target refers to"),"not declared yet");
    assert.equal(read(result.frames[1],"target refers to"),receiver.toUpperCase());
    assert.equal(read(result.frames[0],"Object A · balance"),String(a));
    assert.equal(runLab("objectBalances",{a,b,amount}).result,`${a+amount},${b}`);
  }
});
test("class counter records constructions, never array allocation or reference removal",()=>{
  for(let count=0;count<=8;count++)for(let drop=0;drop<=count;drop++){
    class Account {static created=0;constructor(){Account.created++;}}
    const accounts=Array.from({length:count},()=>new Account());
    for(let i=0;i<drop;i++)accounts[i]=null;
    const result=runLab("classCounter",{count,drop});
    assert.equal(result.result,Account.created);
    assert.equal(read(result.frames[0],"Account.created · class field"),"0");
    assert.equal(result.frames.length,2+count+drop);
    if(count)assert.match(read(result.frames[0],"Array references"),/^0 → null/);
    assert.equal(read(result.frames.at(-1),"Account.created · class field"),String(count));
  }
});
test("guarded withdrawals preserve the invariant and direct writes expose counterexamples",()=>{
  class Account {constructor(balance){this.balance=balance;} withdraw(amount){if(amount<0||amount>this.balance)return false;this.balance-=amount;return true;}}
  for(const balance of [0,10,50,1000])for(const amount of [-1000,-1,0,10,70,1000])for(const mode of ["guarded","direct"]){
    const account=new Account(balance);
    if(mode==="guarded")account.withdraw(amount);else account.balance-=amount;
    const result=runLab("guardedWithdrawal",{balance,amount,mode});
    assert.equal(result.result,account.balance);
    if(mode==="guarded")assert.ok(result.result>=0);
    assert.equal(read(result.frames[0],"Account balance"),String(balance));
  }
});
test("Java access projection states its limited top-level-class rule and never fabricates execution",()=>{
  for(const visibility of ["public","private"]){
    const result=runLab("javaAccessBoundary",{visibility,balance:50});
    assert.equal(result.result,visibility==="public"?"allowed":"blocked");
    assert.equal(read(result.frames.at(-1),"Modeled output"),visibility==="public"?"50":"no execution");
    assert.match(result.source,new RegExp(visibility+" int getBalance"));
  }
});
test("all model source spans are real lines and invalid inputs fail before a trace is returned",()=>{
  for(const [name,input] of [["objectBalances",{a:10,b:20,amount:5}],["instanceReceiver",{a:10,b:20,amount:5,receiver:"b"}],["classCounter",{count:3,drop:1}],["guardedWithdrawal",{balance:50,amount:70,mode:"guarded"}],["javaAccessBoundary",{visibility:"public",balance:50}]]){
    const result=runLab(name,input),lines=result.source.split("\n");
    for(const frame of result.frames)assert.ok(frame.source_line>0&&lines[frame.source_line-1].trim());
    assert.deepEqual(runLab(name,input),result);
  }
  for(const a of ["",NaN,Infinity,-1,1001,0.5,null,true])assert.throws(()=>runLab("objectBalances",{a,b:0,amount:0}));
  assert.throws(()=>runLab("classCounter",{count:2,drop:3}));
  assert.throws(()=>runLab("instanceReceiver",{a:0,b:0,amount:0,receiver:"c"}));
  assert.throws(()=>runLab("javaAccessBoundary",{visibility:"protected",balance:0}));
});

const java=spawnSync("java",["-version"],{encoding:"utf8",timeout:10000});
test("generated Java agrees with native execution and private getter access is rejected",{skip:java.error?"Native Java is unavailable on this host":false},()=>{
  const dir=mkdtempSync(join(tmpdir(),"bountycode-oop-")),file=join(dir,"Main.java");
  try {
    const samples=[
      ["objectBalances",{a:10,b:20,amount:5}],
      ["instanceReceiver",{a:0,b:1000,amount:1000,receiver:"b"}],
      ["classCounter",{count:0,drop:0}],["classCounter",{count:3,drop:3}],
      ...["guarded","direct"].flatMap(mode=>[-5,0,70].map(amount=>["guardedWithdrawal",{balance:50,amount,mode}])),
      ["javaAccessBoundary",{visibility:"public",balance:50}],
      ["javaAccessBoundary",{visibility:"private",balance:50}],
    ];
    for(const [engine,input] of samples){
      const model=runLab(engine,input);writeFileSync(file,model.source);
      const actual=spawnSync("java",[file],{encoding:"utf8",timeout:15000});
      if(engine==="javaAccessBoundary"&&input.visibility==="private"){
        assert.notEqual(actual.status,0);assert.match(actual.stderr,/private access/);assert.equal(actual.stdout,"");
      }else{
        assert.equal(actual.status,0,actual.stderr);
        assert.equal(actual.stdout.replace(/\r\n/g,"\n").trim(),String(engine==="javaAccessBoundary"?input.balance:model.result));
      }
    }
  }finally{rmSync(file,{force:true});rmdirSync(dir);}
});
