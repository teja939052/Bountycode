import assert from "node:assert/strict";
import test from "node:test";
import {DatabaseSync} from "node:sqlite";
import {runLab} from "./engines.mjs";

test("LAG and ROWS/RANGE match SQLite with ties, signed values and partitions",()=>{
  const db=new DatabaseSync(":memory:");
  try{
    db.exec("CREATE TABLE data(id INTEGER, part TEXT, ordering INTEGER, amount INTEGER)");
    for(const rows of [
      [{group:"A",key:1,value:20}],
      [{group:"A",key:1,value:20},{group:"A",key:2,value:35},{group:"A",key:3,value:25}],
      [{group:"B",key:10,value:-2},{group:"A",key:10,value:2},{group:"A",key:10,value:3},{group:"B",key:20,value:9},{group:"A",key:20,value:4}],
    ]){
      db.exec("DELETE FROM data");
      rows.forEach((row,i)=>db.prepare("INSERT INTO data VALUES(?,?,?,?)").run(i+1,row.group,row.key,row.value));
      const input=rows.map(row=>[row.group,row.key,row.value].join(":")).join(",");
      for(let inspect=1;inspect<=rows.length;inspect++){
        const lag=db.prepare("SELECT amount - LAG(amount) OVER (PARTITION BY part ORDER BY ordering,id) AS change FROM data ORDER BY part,ordering,id").all();
        assert.equal(runLab("sqlLag",{rows:input,inspect}).result,lag[inspect-1].change);
        for(const mode of ["ROWS","RANGE"]){
          const ordering=mode==="ROWS"?"ordering,id":"ordering";
          const expected=db.prepare(`SELECT SUM(amount) OVER (PARTITION BY part ORDER BY ${ordering} ${mode} BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS total FROM data ORDER BY part,ordering,id`).all();
          assert.equal(runLab("sqlWindowFrame",{rows:input,inspect,mode}).result,expected[inspect-1].total);
        }
      }
    }
  }finally{db.close()}
});

test("SQL window frames preserve ordered, nullable result columns for the shared renderer",()=>{
  const lag=runLab("sqlLag",{rows:"A:1:20,A:2:35",inspect:2}).frames.at(-1);
  assert.deepEqual(lag.headers,["Row","Partition","Ordering key","Value","Previous value","LAG change"]);
  assert.deepEqual(lag.rows,[[1,"A",1,20,null,null],[2,"A",2,35,20,15]]);
  assert.deepEqual(lag.rowIds,["row-1","row-2"]);
  const range=runLab("sqlWindowFrame",{rows:"A:10:2,A:10:3,A:20:4",inspect:1,mode:"RANGE"}).frames.at(-1);
  assert.equal(range.rows[0].at(-1),5);
});

test("ROW_NUMBER and DENSE_RANK selected counts match SQLite",()=>{
  const db=new DatabaseSync(":memory:");
  try{
    db.exec("CREATE TABLE employees(id INTEGER, part TEXT, name TEXT, salary INTEGER)");
    const rows=[["X","Ada",100],["X","Ben",100],["X","Chen",80],["Y","Dev",90],["Y","Eve",90]];
    rows.forEach(([part,name,salary],i)=>db.prepare("INSERT INTO employees VALUES(?,?,?,?)").run(i+1,part,name,salary));
    for(const mode of ["ROW_NUMBER","DENSE_RANK"]){
      for(let n=1;n<=3;n++){
        const order=mode==="ROW_NUMBER"?"salary DESC,name,id":"salary DESC";
        const expected=db.prepare(`SELECT COUNT(*) AS count FROM (SELECT ${mode}() OVER (PARTITION BY part ORDER BY ${order}) AS rank FROM employees) WHERE rank<=?`).get(n).count;
        assert.equal(runLab("sqlTopN",{rows:rows.map(row=>row.join(":")).join(","),mode,n}).result,expected);
      }
    }
  }finally{db.close()}
});

test("recursive anchors and stop predicates match SQLite including empty recursive members",()=>{
  const db=new DatabaseSync(":memory:");
  try{
    for(const start of [-3,0,1,4,8]){
      for(const limit of [-2,0,4,7]){
        const expected=db.prepare("WITH RECURSIVE nums(n) AS (SELECT ? UNION ALL SELECT n+1 FROM nums WHERE n<?) SELECT n FROM nums").all(start,limit);
        const run=runLab("sqlRecursiveNumbers",{start,limit});
        assert.equal(run.result,expected.length);
        assert.deepEqual(run.rows.map(row=>row.n),expected.map(row=>row.n));
        assert.equal(run.frames[0].cells.length,1);
      }
    }
  }finally{db.close()}
});

test("query-shape inputs reject unsupported modes, invalid row indices and excessive rows",()=>{
  for(const [engine,input] of [
    ["sqlLag",{rows:"A:1:20",inspect:0}],
    ["sqlLag",{rows:"A:1:20",inspect:2}],
    ["sqlLag",{rows:"",inspect:1}],
    ["sqlWindowFrame",{rows:"A:1:20",inspect:1,mode:"GROUPS"}],
    ["sqlTopN",{rows:"A:Ada:20",n:1,mode:"RANK"}],
    ["sqlLag",{rows:Array(13).fill("A:1:20").join(","),inspect:1}],
    ["sqlRecursiveNumbers",{start:"",limit:4}],
  ])assert.throws(()=>runLab(engine,input));
});
