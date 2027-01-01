import {test} from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {runLab} from "./engines.mjs";

test("declared key constraints reject the same rows as SQLite without inferring keys from sample uniqueness",()=>{
  for(const emailKey of [0,1])for(const rows of ["","1:a@x:Anu,2:b@x:Dev","1:a@x:Anu,1:b@x:Dev","1:a@x:Anu,2:a@x:Dev"]){
    for(const key of ["id","email","name","id+email","id+name","email+name"]){
      const model=runLab("declaredKeys",{emailKey,rows,key}),db=new DatabaseSync(":memory:");
      try{
        const statements=model.source.split("\n");db.exec(statements[0]);
        for(const sql of statements.slice(1)){try{db.exec(sql);}catch(error){assert.match(error.message,/UNIQUE constraint failed/);}}
        const actual=db.prepare("SELECT id,email,name FROM Student ORDER BY id").all().map(row=>({...row}));
        assert.deepEqual(model.rows,actual);
        const minimal=["id",...(emailKey?["email"]:[])];
        assert.equal(model.result,minimal.includes(key)?"candidate":minimal.some(column=>key.split("+").includes(column))?"superkey":"neither");
      }finally{db.close();}
    }
  }
});
test("normalizing removes the repeated-name update anomaly in real SQL",()=>{
  for(const mode of ["repeated","normalized"])for(const row of [1,2,3])for(const name of ["Anu","Mira"]){
    const model=runLab("dependencyUpdate",{rows:"1:10:Anu,1:20:Anu,2:10:Dev",mode,row,name}),db=new DatabaseSync(":memory:");
    try{
      const statements=model.source.split("\n");for(const sql of statements.slice(0,-1))db.exec(sql);
      const actual=db.prepare(statements.at(-1)).all().map(row=>({...row}));
      assert.deepEqual([...model.rows].sort((a,b)=>a.student-b.student||a.course-b.course),actual);
      const query=mode==="normalized"?"SELECT student,course,name FROM Enrollment JOIN Student ON student=id":"SELECT student,course,name FROM Enrollment";
      const conflicts=db.prepare(`SELECT student FROM (${query}) GROUP BY student HAVING COUNT(DISTINCT name)>1`).all();
      assert.equal(model.result,conflicts.length);
      if(mode==="normalized")assert.equal(model.result,0);
    }finally{db.close();}
  }
});
test("schema and current tuples agree with SQLite through empty states, key conflicts and ALTER TABLE",()=>{
  for(const rows of ["","1:Anu","1:Anu,2:Dev"])for(const action of ["insert","delete"])for(const id of [1,3])for(const addEmail of [0,1]){
    const input={rows,action,id,name:"Mira",addEmail};
    const schema=runLab("schemaChange",input),instance=runLab("relationChange",input),db=new DatabaseSync(":memory:");
    try{
      for(const sql of schema.source.split("\n")){try{db.exec(sql);}catch(error){assert.match(error.message,/UNIQUE constraint failed/);}}
      const actual=db.prepare("SELECT id,name FROM Student ORDER BY id").all().map(row=>({...row}));
      assert.deepEqual([...schema.rows].sort((a,b)=>a.id-b.id),actual);
      assert.equal(instance.result,actual.length);
      const columns=db.prepare("PRAGMA table_info(Student)").all().map(row=>row.name);
      assert.deepEqual(schema.columns,columns);assert.equal(schema.result,columns.length);
      if(addEmail)assert.ok(db.prepare("SELECT email FROM Student").all().every(row=>row.email===null));
    }finally{db.close();}
  }
});
test("the visibility model distinguishes PostgreSQL from a hypothetical dirty read",()=>{
  for(const committed of [0,100,1000])for(const pending of [0,70,1000])for(const mode of ["postgres committed","postgres uncommitted","hypothetical dirty"]){
    const model=runLab("transactionVisibility",{committed,pending,mode});
    assert.equal(model.result,mode==="hypothetical dirty"?pending:committed);
    assert.equal(model.frames.at(-1).cells.find(c=>c.label==="Committed balance").value,String(committed));
    assert.equal(model.frames[1].cells.find(c=>c.label==="T1 pending write").value,String(pending));
  }
});
test("invalid relation inputs cannot fabricate a valid trace",()=>{
  assert.throws(()=>runLab("dependencyUpdate",{rows:"1:10:Anu,1:20:Dev",row:1,name:"Mira",mode:"normalized"}),/Start with rows satisfying/);
  assert.throws(()=>runLab("relationChange",{rows:"1:Anu,1:Dev",action:"delete",id:1}),/must be unique/);
  assert.throws(()=>runLab("declaredKeys",{rows:"1:missing",emailKey:1,key:"id"}),/colon-separated/);
  assert.throws(()=>runLab("transactionVisibility",{committed:100,pending:70,mode:"serializable"}),/Choose/);
});

test("atomic upsert preserves an existing signup on a unique email conflict with DO NOTHING",()=>{
  const model=runLab("atomicUpsert",{email1:"student@example.org",name1:"Anu",email2:"student@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 1",action:"do nothing"});
  assert.equal(model.result,"1 row(s): 1 inserted, 1 conflict(s), 1 skipped, 0 updated.");
  assert.deepEqual(model.stats,{inserted:1,conflicts:1,skipped:1,updated:0,uniqueEmails:true});
  assert.match(model.source,/email TEXT NOT NULL UNIQUE/);
  assert.match(model.source,/ON CONFLICT \(email\) DO NOTHING/);
  assert.equal(model.frames[1].cells[0].value,"no row");
  assert.equal(model.frames[1].cells[1].value,"no row");
});

test("atomic upsert updates only the permitted name field after the unique index resolves a conflict",()=>{
  const model=runLab("atomicUpsert",{email1:"student@example.org",name1:"Anu",email2:"student@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 1",action:"do update"});
  assert.equal(model.result,"1 row(s): 1 inserted, 1 conflict(s), 0 skipped, 1 updated.");
  assert.deepEqual(model.stats,{inserted:1,conflicts:1,skipped:0,updated:1,uniqueEmails:true});
  assert.match(model.source,/ON CONFLICT \(email\) DO UPDATE SET name = EXCLUDED\.name/);
  assert.doesNotMatch(model.source,/SET (?:email|id)\s*=/);
  assert.equal(model.rows.length,1);
});

test("atomic upsert order changes the DO NOTHING winner, while different emails do not conflict",()=>{
  const reverse=runLab("atomicUpsert",{email1:"student@example.org",name1:"Anu",email2:"student@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 2",action:"do nothing"});
  assert.equal(reverse.rows[0].name,"Mira");
  const distinct=runLab("atomicUpsert",{email1:"anu@example.org",name1:"Anu",email2:"mira@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 1",action:"do update"});
  assert.equal(distinct.stats.inserted,2);
  assert.equal(distinct.stats.conflicts,0);
  assert.equal(distinct.rows.length,2);
});

test("atomic upsert rejects invalid emails and unsupported conflict actions",()=>{
  assert.throws(()=>runLab("atomicUpsert",{email1:"not-an-email",name1:"Anu",email2:"student@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 1",action:"do nothing"}),/valid email/);
  assert.throws(()=>runLab("atomicUpsert",{email1:"student@example.org",name1:"Anu",email2:"student@example.org",name2:"Mira",bothPrecheck:1,firstRequest:"request 1",action:"replace"}),/Choose/);
});
