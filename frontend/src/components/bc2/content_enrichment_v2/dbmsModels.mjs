// Public relational teaching models. SQL is illustrative; reference tests use real databases.
import {dbmsPostgresModels,replayPostgresIndexPlan} from './dbmsPostgresReplay.mjs';
const cell=(label,value)=>({label,value:String(value)});
function integer(value,min=0,max=9999){
  if(!["string","number"].includes(typeof value)||!String(value).trim()||!Number.isSafeInteger(Number(value))||Number(value)<min||Number(value)>max)throw Error(`Use a whole number from ${min} to ${max}.`);
  return Number(value);
}
function name(value){const text=String(value).trim();if(!/^[A-Za-z][A-Za-z0-9_ @.\-]{0,39}$/.test(text))throw Error("Use 1–40 letters, digits, spaces, _, @, . or -; start with a letter.");return text;}
function rows(value,width){
  if(!String(value).trim())return [];
  const data=String(value).split(",").map(row=>row.split(":"));
  if(data.length>8||data.some(row=>row.length!==width))throw Error(`Use at most 8 rows, each with ${width} colon-separated fields.`);
  return data;
}
function option(value,options){const text=String(value).trim().toLowerCase();if(!options.includes(text))throw Error(`Choose ${options.join(" or ")}.`);return text;}
const quote=text=>"'"+text.replaceAll("'","''")+"'";
const frame=(title,detail,cells)=>({title,detail,cells});

function declaredKeys(input){
  const emailKey=integer(input.emailKey,0,1)===1;
  const selected=option(input.key,["id","email","name","id+email","id+name","email+name"]);
  const incoming=rows(input.rows,3).map(([id,email,label])=>({id:integer(id),email:name(email),name:name(label)}));
  const accepted=[],schema=`CREATE TABLE Student (id INTEGER NOT NULL PRIMARY KEY, email TEXT NOT NULL${emailKey?" UNIQUE":""}, name TEXT NOT NULL);`;
  const source=[schema];
  const cells=()=>[cell("Declared candidate keys",emailKey?"{id}, {email}":"{id}"),cell("Current rows",accepted.length),...accepted.map(row=>cell(`id ${row.id}`,`${row.email} · ${row.name}`))];
  const frames=[frame("Declare keys before rows","A candidate key is minimal and unique in all legal states. Name is not declared unique, even if current names differ.",cells())];
  for(const row of incoming){
    const conflict=accepted.some(old=>old.id===row.id||(emailKey&&old.email===row.email));
    source.push(`INSERT INTO Student VALUES (${row.id}, ${quote(row.email)}, ${quote(row.name)});`);
    if(!conflict)accepted.push(row);
    frames.push({...frame(conflict?"Reject a key conflict":"Insert a legal row",conflict?"The declared uniqueness constraint rejects this row. Existing rows are unchanged.":"The row satisfies the primary key and any declared email uniqueness constraint.",cells()),source_line:source.length});
  }
  const attributes=selected.split("+"),containsKey=attributes.includes("id")||(emailKey&&attributes.includes("email"));
  const result=containsKey?(attributes.length===1?"candidate":"superkey"):"neither";
  frames.push(frame("Test minimality",`${selected} is ${result}. This follows the declared constraints, not accidental uniqueness in the sample.`,[...cells(),cell("Selected attributes",selected),cell("Classification",result)]));
  return {frames,result,rows:accepted,source:source.join("\n")};
}

function dependencyUpdate(input){
  const records=rows(input.rows,3).map(([student,course,label])=>({student:integer(student),course:integer(course),name:name(label)}));
  if(!records.length)throw Error("Enter at least one enrollment row.");
  const seen=new Set(),studentNames=new Map();
  for(const row of records){
    const key=`${row.student}:${row.course}`;
    if(seen.has(key))throw Error("Each student/course pair must be unique.");seen.add(key);
    if(studentNames.has(row.student)&&studentNames.get(row.student)!==row.name)throw Error("Start with rows satisfying StudentID → StudentName, then change one name.");
    studentNames.set(row.student,row.name);
  }
  const index=integer(input.row,1,records.length)-1,newName=name(input.name),mode=option(input.mode,["repeated","normalized"]),target=records[index];
  const cells=()=>records.map(row=>cell(`Student ${row.student} · course ${row.course}`,row.name));
  const frames=[frame("Start with a consistent relation","StudentID → StudentName is a declared rule about all legal data, not a conclusion inferred from this sample.",cells())];
  let source;
  if(mode==="normalized"){
    source=["CREATE TABLE Student (id INTEGER PRIMARY KEY, name TEXT NOT NULL);","CREATE TABLE Enrollment (student INTEGER, course INTEGER, PRIMARY KEY(student, course), FOREIGN KEY(student) REFERENCES Student(id));",
      ...[...studentNames].map(([id,label])=>`INSERT INTO Student VALUES (${id}, ${quote(label)});`),
      ...records.map(row=>`INSERT INTO Enrollment VALUES (${row.student}, ${row.course});`),
      `UPDATE Student SET name = ${quote(newName)} WHERE id = ${target.student};`,
      "SELECT student, course, name FROM Enrollment JOIN Student ON student = id ORDER BY student, course;"];
    for(const row of records)if(row.student===target.student)row.name=newName;
  }else{
    source=["CREATE TABLE Enrollment (student INTEGER, course INTEGER, name TEXT NOT NULL, PRIMARY KEY(student, course));",...records.map(row=>`INSERT INTO Enrollment VALUES (${row.student}, ${row.course}, ${quote(row.name)});`),
      `UPDATE Enrollment SET name = ${quote(newName)} WHERE student = ${target.student} AND course = ${target.course};`,"SELECT student, course, name FROM Enrollment ORDER BY student, course;"];
    records[index]={...target,name:newName};
  }
  frames.push({...frame("Apply one update",mode==="normalized"?"Update one Student tuple. Every joined enrollment reads the same name.":"Update one repeated copy. Other rows for the same student keep their earlier name.",cells()),source_line:source.length-1});
  const groups=new Map();
  for(const row of records){if(!groups.has(row.student))groups.set(row.student,new Set());groups.get(row.student).add(row.name);}
  const conflicts=[...groups].filter(([,names])=>names.size>1).map(([id])=>id);
  frames.push(frame("Check the dependency",conflicts.length?"Equal StudentID values now disagree on StudentName. This is an update anomaly.":"Every pair agreeing on StudentID still agrees on StudentName.",[...cells(),cell("Conflicting student IDs",conflicts.join(",")||"none")]));
  return {frames,result:conflicts.length,rows:records,source:source.join("\n")};
}

function relationChange(input,schemaQuestion){
  const incoming=rows(input.rows,2).map(([id,label])=>({id:integer(id),name:name(label)}));
  if(new Set(incoming.map(row=>row.id)).size!==incoming.length)throw Error("Initial student IDs must be unique.");
  const action=option(input.action,["insert","delete"]),id=integer(input.id),label=action==="insert"?name(input.name):"",addEmail=schemaQuestion&&integer(input.addEmail,0,1)===1;
  const current=incoming.map(row=>({...row})),columns=["id","name"];
  const source=["CREATE TABLE Student (id INTEGER NOT NULL PRIMARY KEY, name TEXT NOT NULL);",...current.map(row=>`INSERT INTO Student VALUES (${row.id}, ${quote(row.name)});`)];
  const cells=()=>[cell("Schema columns",columns.join(", ")),cell("Declared key","id"),cell("Current tuples",current.length),...current.map(row=>cell(`id ${row.id}`,row.name+(columns.includes("email")?" · email NULL":"")))];
  const frames=[frame("Inspect schema and instance","The schema exists even when the current instance is empty.",cells())];
  let conflict=false;
  if(action==="insert"){
    conflict=current.some(row=>row.id===id);
    source.push(`INSERT INTO Student VALUES (${id}, ${quote(label)});`);
    if(!conflict)current.push({id,name:label});
  }else{
    source.push(`DELETE FROM Student WHERE id = ${id};`);
    const position=current.findIndex(row=>row.id===id);if(position>=0)current.splice(position,1);
  }
  frames.push({...frame(conflict?"Reject duplicate key":"Apply a data change",conflict?"The key constraint preserves the existing instance.":"INSERT and DELETE affect current tuples, not the declared columns or key.",cells()),source_line:source.length});
  if(addEmail){
    columns.push("email");source.push("ALTER TABLE Student ADD COLUMN email TEXT;");
    frames.push({...frame("Change the schema","ALTER TABLE adds a nullable column. Existing tuple count stays the same and each existing email is NULL.",cells()),source_line:source.length});
  }
  return {frames,result:schemaQuestion?columns.length:current.length,rows:current,columns,source:source.join("\n")};
}

function transactionVisibility(input){
  const committed=integer(input.committed,0,1000),pending=integer(input.pending,0,1000);
  const mode=option(input.mode,["postgres committed","postgres uncommitted","hypothetical dirty"]);
  const dirty=mode==="hypothetical dirty",observed=dirty?pending:committed;
  const frames=[
    frame("Committed starting value","Both transactions begin from the committed value.",[cell("Committed balance",committed),cell("T1 pending write","none")]),
    frame("T1 writes without committing","The writer has a pending version, not a new committed value.",[cell("Committed balance",committed),cell("T1 pending write",pending)]),
    frame("T2 reads",dirty?"This hypothetical weak-isolation schedule permits a dirty read. It is not PostgreSQL behavior.":"PostgreSQL does not permit dirty reads. READ UNCOMMITTED behaves as READ COMMITTED here.",[cell("T2 observed balance",observed),cell("Visibility model",mode)]),
    frame("T1 rolls back","Rollback discards the pending write. A dirty read can depend on a change that is later rolled back.",[cell("Committed balance",committed),cell("T1 pending write","discarded"),cell("Earlier T2 observation",observed)]),
  ];
  return {frames,result:observed};
}

function email(value){
  const text=String(value).trim();
  if(text.length>80||!/^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(text))throw Error("Use a valid email address under 81 characters.");
  return text;
}

function atomicUpsert(input){
  const addresses=[email(input.email1),email(input.email2)];
  const names=[name(input.name1),name(input.name2)];
  const action=option(input.action,["do nothing","do update"]);
  const first=option(input.firstRequest,["request 1","request 2"]);
  const bothPrecheck=integer(input.bothPrecheck,0,1)===1;
  const order=first==="request 1"?[0,1]:[1,0],source=["CREATE TABLE Signup (id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL);"];
  const frames=[],rows=[];let inserted=0,conflicts=0,skipped=0,updated=0,nextId=1;
  const table=()=>rows.map(row=>[row.id,row.email,row.name]);
  frames.push(frame("Declare the unique invariant","The database enforces at most one Signup row for each email, including across concurrent transactions.",[cell("Constraint","UNIQUE(email)"),cell("Rows",0)]));
  if(bothPrecheck){
    frames.push(frame("Both requests check before either insert","Both SELECT checks can observe no row. The check is only an observation; it does not reserve the email.",[cell("Request 1 SELECT",rows.some(row=>row.email===addresses[0])?"found":"no row"),cell("Request 2 SELECT",rows.some(row=>row.email===addresses[1])?"found":"no row"),cell("Rows",0)]));
  }
  for(const index of order){
    const address=addresses[index],label=names[index],conflict=rows.some(row=>row.email===address);
    const suffix=action==="do nothing"?"DO NOTHING":"DO UPDATE SET name = EXCLUDED.name";
    source.push(`INSERT INTO Signup (email, name) VALUES (${quote(address)}, ${quote(label)}) ON CONFLICT (email) ${suffix};`);
    if(!conflict){
      rows.push({id:nextId++,email:address,name:label});inserted++;
      frames.push({...frame(`Request ${index+1} inserts`,"The unique key is not present, so this request creates one row.",[cell("Rows",rows.length),...table().map(([id,emailValue,nameValue])=>cell(`id ${id}`,`${emailValue} · ${nameValue}`))]),source_line:source.length});
      continue;
    }
    conflicts++;
    if(action==="do nothing")skipped++;
    else {const existing=rows.find(row=>row.email===address);existing.name=label;updated++}
    frames.push({...frame(action==="do nothing"?`Request ${index+1} does nothing on conflict`:`Request ${index+1} updates the permitted field`,action==="do nothing"?"The unique constraint detects the conflict; DO NOTHING preserves the existing row and all its fields.":"The unique constraint detects the conflict; this statement changes name only. The unique email and row id remain unchanged.",[cell("Conflict key",address),cell("Action",action.toUpperCase()),...table().map(([id,emailValue,nameValue])=>cell(`id ${id}`,`${emailValue} · ${nameValue}`))]),source_line:source.length});
  }
  const stats={inserted,conflicts,skipped,updated,uniqueEmails:new Set(rows.map(row=>row.email)).size===rows.length};
  return {frames,result:`${rows.length} row(s): ${inserted} inserted, ${conflicts} conflict(s), ${skipped} skipped, ${updated} updated.`,stats,rows:rows.map(row=>({...row})),source:source.join("\n")};
}
function externalProjection(input){
  const role=option(input.role,["payroll","directory"]),salary=integer(input.salary,0,1000000),person=name(input.person);
  const fields=role==="payroll"?{name:person,salary}:{name:person};
  return {frames:[
    frame("Read the conceptual record","The example employee relation has name and salary.",[cell("Name",person),cell("Salary",salary)]),
    frame("Select the external view","Payroll exposes salary; directory exposes name only. Actual access requires database permissions on the underlying relation and views.",Object.entries(fields).map(([k,v])=>cell(k,v)))
  ],result:Object.keys(fields).join(",")};
}
function storageAbstraction(input){
  const layout=option(input.layout,["heap","btree"]),id=integer(input.id,1,3);
  const records=[{id:1,name:"Anu"},{id:2,name:"Dev"},{id:3,name:"Mira"}];
  return {frames:[
    frame("Choose a conceptual storage organization","The heap and B-tree are illustrative physical organizations. They do not imply a particular optimizer decision.",[cell("Organization",layout),cell("Query","SELECT name FROM Student WHERE id = "+id)]),
    frame("Preserve the logical result","The requested row has the same logical values regardless of storage organization. No actual database I/O or timing is measured.",[cell("Name",records[id-1].name)])
  ],result:records[id-1].name};
}
function logicalIndependence(input){
  const layout=option(input.layout,["single","split"]),id=integer(input.id,1,3);
  const people=[{id:1,name:"Anu",dept:"IT"},{id:2,name:"Dev",dept:"HR"},{id:3,name:"Mira",dept:"IT"}];
  const person=people[id-1];
  return {frames:[
    frame("Choose internal logical representation","The original relation stores name and department together. A split stores Student and StudentDepartment with matching IDs.",[cell("Representation",layout),cell("Student ID",id)]),
    frame("Expose the original interface","In this example every student has one department row. A join on the declared ID restores the old projection after the split.",[cell("Name",person.name),cell("Department",person.dept)])
  ],result:person.name+","+person.dept};
}
function catalogStatistics(input){
  const rows=integer(input.rows,0,1000000),percent=integer(input.percent,0,100),matches=Math.round(rows*percent/100);
  return {frames:[
    frame("Read the catalog estimate","This example supplies estimated cardinality and selectivity. A real optimizer consults catalog statistics, which can be stale.",[cell("Estimated rows",rows),cell("Estimated selectivity %",percent)]),
    frame("Distinguish estimates from execution","Multiply estimated cardinality by selectivity and round to a whole row in this simplified example. The estimate is not actual execution evidence.",[cell("Estimated matching rows",matches),cell("Observed rows","not measured")])
  ],result:matches};
}
function conceptualEnrollment(input){
  const students=String(input.students).trim().split(",").map(v=>integer(v,1,9999));
  const courses=String(input.courses).trim().split(",").map(v=>integer(v,1,9999));
  if(students.length>8||courses.length>8||new Set(students).size!==students.length||new Set(courses).size!==courses.length)throw Error("Use 1–8 distinct student and course IDs.");
  const pairs=rows(input.enrollments,2).map(([s,c])=>[integer(s,1,9999),integer(c,1,9999)]);
  const valid=[],seen=new Set();
  for(const [s,c] of pairs){const key=s+":"+c;if(students.includes(s)&&courses.includes(c)&&!seen.has(key)){seen.add(key);valid.push([s,c]);}}
  return {frames:[
    frame("Read the conceptual entities","Student and Course are independent entity sets.",[cell("Student IDs",students.join(",")),cell("Course IDs",courses.join(","))]),
    frame("Resolve the Enrollment relationship","Each enrollment references existing entities and a student-course pair may appear only once.",valid.map(([s,c])=>cell("Enrollment",s+":"+c)))
  ],result:valid.length,rows:valid};
}
function enrollmentKey(input){
  const selected=option(input.key,["student","course","student+course"]);
  const attempts=rows(input.rows,2).map(([s,c])=>[integer(s,1,9999),integer(c,1,9999)]);
  const accepted=[],seen=new Set(),frames=[frame("Declare the business rule","A student may enroll in several courses, and a course may contain several students. The pair is the declared key, even if sample data happens to be unique.",[cell("Declared key","student+course")])];
  for(const [s,c] of attempts){const key=s+":"+c,duplicate=seen.has(key);if(!duplicate){seen.add(key);accepted.push([s,c])}frames.push(frame(duplicate?"Reject repeated pair":"Accept distinct pair","Enforce uniqueness only for the complete pair.",[cell("Student",s),cell("Course",c),cell("Accepted rows",accepted.length)]))}
  const result=selected==="student+course"?"candidate":"neither";
  frames.push(frame("Classify key","Neither attribute alone is guaranteed unique in every legal instance.",[cell("Selected attributes",selected),cell("Classification",result)]));
  return {frames,result,rows:accepted};
}
function keyChoice(input){
  const primary=option(input.primary,["id","email"]),selected=option(input.selected,["id","email"]);
  return {frames:[
    frame("Declare both candidate keys","ID and non-null unique email are each independently sufficient to identify the row.",[cell("Candidate keys","id, email")]),
    frame("Choose a primary key","The other declared candidate remains an alternate key.",[cell("Primary",primary),cell("Selected",selected),cell("Classification",selected===primary?"primary":"alternate")])
  ],result:selected===primary?"primary":"alternate"};
}
function identityConstraint(input){
  const mode=option(input.mode,["surrogate","natural"]),values=String(input.values??"").trim().split(",");
  if(!values.length||values.length>8||values.some(v=>!/^[A-Za-z0-9-]{1,24}$/.test(v.trim())))throw Error("Use 1–8 simple nonempty identifier tokens.");
  const accepted=[],seen=new Set(),frames=[frame("Declare the identifying rule",mode==="surrogate"?"Customer ID is generated; tax ID has a separate unique constraint.":"ISBN is the declared natural identifier for a book edition (tokens here are illustrative; ISBN checksum is not validated).",[cell("Primary key",mode==="surrogate"?"generated id":"ISBN"),cell("Business identifier",mode==="surrogate"?"tax ID":"ISBN")])];
  for(const raw of values){const value=raw.trim(),duplicate=seen.has(value);if(!duplicate){seen.add(value);accepted.push({id:mode==="surrogate"?accepted.length+1:value,business:value})}frames.push(frame(duplicate?"Reject duplicate identifier":"Store distinct identifier",mode==="surrogate"?"A new generated ID cannot waive the tax-ID uniqueness constraint.":"The natural-key uniqueness constraint applies to the ISBN.",[cell("Business identifier",value),cell("Rows",accepted.length)]))}
  return {frames,result:accepted.length,rows:accepted};
}
function relationshipRows(input){
  const mode=option(input.mode,["one-to-one","one-to-many","many-to-many","required","weak","phones"]);
  const parentIds=String(input.parents??"").trim().split(",").map(v=>integer(v,1,9999));
  if(parentIds.length>8||new Set(parentIds).size!==parentIds.length)throw Error("Use 1–8 distinct owner IDs.");
  const pairs=rows(input.relationships,2),accepted=[],frames=[frame("Declare relationship constraints","Each example relationship uses explicit ownership and uniqueness rules.",[cell("Relationship",mode),cell("Owners",parentIds.join(","))])];
  for(const [ownerRaw,memberRaw] of pairs){
    const owner=ownerRaw.trim().toUpperCase()==="NULL"?null:integer(ownerRaw,1,9999);
    const member=memberRaw.trim();if(!/^[A-Za-z0-9+-]{1,20}$/.test(member))throw Error("Use simple nonempty member identifiers.");
    const ownerExists=parentIds.includes(owner),samePair=accepted.some(x=>x.owner===owner&&x.member===member);
    const memberTaken=accepted.some(x=>x.member===member),ownerTaken=accepted.some(x=>x.owner===owner);
    const valid=ownerExists&&!samePair&&(!(mode==="one-to-one"||mode==="one-to-many"||mode==="required")||!memberTaken)&&(mode!=="one-to-one"||!ownerTaken);
    if(valid)accepted.push({owner,member});
    frames.push(frame(valid?"Accept relationship":"Reject relationship","Check mandatory owner reference and relevant uniqueness constraints.",[cell("Owner",owner??"NULL"),cell("Member",member),cell("Accepted rows",accepted.length)]))
  }
  return {frames,result:accepted.length,rows:accepted};
}
function derivedAge(input){
  function date(raw){const s=String(raw),m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(s);if(!m)throw Error("Use YYYY-MM-DD.");const y=Number(m[1]),mo=Number(m[2]),day=Number(m[3]);if(y<1900||y>2100)throw Error("Use years 1900–2100.");const d=new Date(Date.UTC(y,mo-1,day));if(d.getUTCFullYear()!==y||d.getUTCMonth()!==mo-1||d.getUTCDate()!==day)throw Error("Use a valid calendar date.");return {s,y,mo,day};}
  const birth=date(input.birth),reference=date(input.reference);if(reference.s<birth.s)throw Error("Reference date must not precede birth.");
  const before=reference.mo<birth.mo||(reference.mo===birth.mo&&reference.day<birth.day),age=reference.y-birth.y-(before?1:0);
  return {frames:[frame("Read stored and reference attributes","Birth date is stored; age is derived from the reference date.",[cell("Birth",birth.s),cell("Reference",reference.s)]),frame("Count completed years","This example uses the month/day anniversary rule (a leap-day birthday advances on March 1 in nonleap years).",[cell("Birthday passed",before?"no":"yes"),cell("Completed years",age)])],result:age};
}
function addressParts(input){
  const street=name(input.street),city=name(input.city),postcode=String(input.postcode).trim();
  if(!/^[A-Za-z0-9 -]{1,12}$/.test(postcode))throw Error("Use a simple postcode.");
  return {frames:[frame("Represent a composite attribute","Address contains separate meaningful components.",[cell("Street",street),cell("City",city),cell("Postcode",postcode)]),frame("Project the requested attribute","A query can use the city component without parsing an undifferentiated address string.",[cell("City",city)])],result:city};
}
function enrollmentAnomaly(input){
  const design=option(input.design,["repeated","normalized"]),operation=option(input.operation,["insert-course","delete-last"]);
  const courses=design==="normalized"?1:0;
  const result=operation==="insert-course"?(design==="normalized"?"stored":"blocked"):(courses===1?"retained":"lost");
  return {frames:[frame("Inspect the representation","Repeated design stores course title only in Enrollment; normalized design stores Course independently.",[cell("Design",design),cell("Operation",operation)]),frame("Apply the change",operation==="insert-course"?"An enrollment-only schema cannot store a course without a student under these constraints.":"Deleting the last enrollment removes the only repeated title unless Course is separate.",[cell("Course information",result)])],result};
}
function departmentUpdate(input){
  const design=option(input.design,["repeated","normalized"]),employees=integer(input.employees,1,8),updated=integer(input.updated,1,employees);
  const result=design==="repeated"&&updated<employees?"conflict":"consistent";
  return {frames:[frame("Declare department dependency","Department ID determines department name. Every employee in this fixture references the same department.",[cell("Employees",employees),cell("Storage",design)]),frame("Rename department",design==="normalized"?"Change one Department record, so all employee joins see the same name.":"Updating only a subset of copied names can create contradictory department values.",[cell("Copied rows updated",design==="normalized"?"not applicable":updated),cell("Dependency",result)])],result};
}
function gradedEnrollment(input){
  const students=String(input.students).trim().split(",").map(v=>integer(v,1,9999)),courses=String(input.courses).trim().split(",").map(v=>integer(v,1,9999));
  if(students.length>8||courses.length>8||new Set(students).size!==students.length||new Set(courses).size!==courses.length)throw Error("Use distinct IDs.");
  const accepted=[],seen=new Set(),frames=[frame("Declare a junction relation","Student and Course have separate keys; Enrollment adds grade to their relationship.",[cell("Key","student+course"),cell("Payload","grade")])];
  for(const [s,c,g] of rows(input.enrollments,3)){const student=integer(s,1,9999),course=integer(c,1,9999),grade=integer(g,0,100),key=student+":"+course;const valid=students.includes(student)&&courses.includes(course)&&!seen.has(key);if(valid){seen.add(key);accepted.push({student,course,grade})}frames.push(frame(valid?"Store enrollment":"Reject enrollment","Grade belongs to the student-course relationship; it is not part of its identity.",[cell("Pair",key),cell("Grade",grade),cell("Accepted rows",accepted.length)]))}
  return {frames,result:accepted.length,rows:accepted};
}
function attrSet(raw,empty=false){
  const s=String(raw??"").trim().toUpperCase();
  if((!empty&&!s)||!/^([A-Z]*)$/.test(s)||new Set(s).size!==s.length||s.length>6)throw Error("Use up to six distinct letters A–Z.");
  return [...s].sort().join("");
}
const includesAttrs=(a,b)=>[...b].every(x=>a.includes(x));
const combineAttrs=(a,b)=>[...new Set(a+b)].sort().join("");
function fdList(raw,universe){
  const text=String(raw??"").trim();if(!text)return [];
  const entries=text.split(",");if(entries.length>16)throw Error("Use at most 16 dependencies.");
  return entries.map(entry=>{const parts=entry.split("->");if(parts.length!==2)throw Error("Use A->B, B->C.");const left=attrSet(parts[0],true),right=attrSet(parts[1]);if(!includesAttrs(universe,left+right))throw Error("Dependency attributes must belong to the relation.");return [left,right]});
}
function closureOf(start,fds,trace){
  let result=start,changed=true;
  while(changed){changed=false;for(const [left,right] of fds){if(!includesAttrs(result,left))continue;const next=combineAttrs(result,right);if(next!==result){result=next;changed=true;if(trace)trace(left,right,result)}}}
  return result;
}
function subsetsOf(s){return Array.from({length:1<<s.length},(_,mask)=>[...s].filter((_,i)=>mask&(1<<i)).join("")).sort((a,b)=>a.length-b.length||a.localeCompare(b))}
function fdClosure(input){
  const relation=attrSet(input.relation),fds=fdList(input.fds,relation),start=attrSet(input.start,true),target=attrSet(input.target??"",true),mode=option(input.mode,["closure","implied","full"]);
  if(!includesAttrs(relation,start+target))throw Error("Use attributes in the relation.");
  const frames=[frame("Start attribute closure","Closure begins with the determinant itself.",[cell("Start",start||"∅")])];
  const closure=closureOf(start,fds,(l,r,s)=>frames.push(frame("Apply a dependency","Its determinant is contained in the current closure.",[cell("Dependency",l+"->"+r),cell("Closure",s)])));
  let result=closure;
  if(mode==="implied")result=includesAttrs(closure,target)?"implied":"not implied";
  if(mode==="full"){const proper=subsetsOf(start).filter(s=>s!==start).find(s=>includesAttrs(closureOf(s,fds),target));result=!includesAttrs(closure,target)?"not implied":proper!==undefined?"partial":"full";frames.push(frame("Check proper subsets","A full dependency is implied by the determinant and not by any proper subset.",[cell("Smaller determinant",proper===undefined?"none":proper||"∅")]))}
  frames.push(frame("Read the result","Dependencies are inferred from declared rules, not from accidental uniqueness in observed rows.",[cell("Closure",closure||"∅"),cell("Result",result)]));
  return {frames,result};
}
function fdCover(input){
  const relation=attrSet(input.relation),fds=fdList(input.fds,relation),mode=option(input.mode,["split","remove-attribute","remove-fd"]);
  let next=fds.map(([l,r])=>[l,r]);const frames=[frame("Read the declared dependency set","The transformation must preserve all implied dependencies.",[cell("Before",fds.map(x=>x.join("->")).join(","))])];
  if(mode==="split")next=fds.flatMap(([l,r])=>[...r].map(a=>[l,a]));
  else {
    const index=integer(input.index,1,fds.length)-1,[l,r]=fds[index];
    if(mode==="remove-fd"){const remaining=fds.filter((_,i)=>i!==index);if(includesAttrs(closureOf(l,remaining),r))next=remaining;}
    else {const attr=attrSet(input.attribute);if(attr.length!==1||!l.includes(attr))throw Error("Choose one determinant attribute.");const smaller=l.replace(attr,"");if(includesAttrs(closureOf(smaller,fds),r))next[index]=[smaller,r];}
  }
  const result=next.map(([l,r])=>l+"->"+r).join(",");
  frames.push(frame("Compare equivalent cover","Split RHS, remove only a proven extraneous attribute, or remove only an implied dependency.",[cell("After",result||"∅")]));
  return {frames,result:result||"empty"};
}
function fdNormalForm(input){
  const relation=attrSet(input.relation),fds=fdList(input.fds,relation),mode=option(input.mode,["2nf","3nf","bcnf"]),sets=subsetsOf(relation);
  const candidates=[];
  for(const s of sets)if(includesAttrs(closureOf(s,fds),relation)&&!candidates.some(k=>includesAttrs(s,k)))candidates.push(s);
  const prime=candidates.reduce(combineAttrs,""),violations=[];
  for(const left of sets){const right=closureOf(left,fds);for(const a of right){if(left.includes(a))continue;const superkey=includesAttrs(right,relation),isPrime=prime.includes(a),partial=candidates.some(k=>k!==left&&includesAttrs(k,left));
    if(mode==="2nf"?!isPrime&&partial:mode==="3nf"?!superkey&&!isPrime:!superkey)violations.push((left||"∅")+"->"+a);}}
  return {frames:[frame("Find minimal candidate keys","Enumerate determinants up to six attributes and calculate closures.",[cell("Keys",candidates.map(k=>k||"∅").join(",")),cell("Prime attributes",prime||"none")]),frame("Check the normal form","2NF checks nonprime dependencies on proper key subsets; 3NF allows prime RHS or superkey determinants; BCNF requires superkey determinants for nontrivial dependencies.",[cell("Normal form",mode),cell("Example violation",violations[0]??"none")])],result:violations.length?"violated":"satisfied"};
}
function fdDecomposition(input){
  const relation=attrSet(input.relation),fds=fdList(input.fds,relation),left=attrSet(input.left),right=attrSet(input.right),mode=option(input.mode,["lossless","preserved"]);
  if(combineAttrs(left,right)!==relation)throw Error("Components must together equal the relation.");
  const common=[...left].filter(a=>right.includes(a)).join("");
  let result,detail,cells;
  if(mode==="lossless"){
    const closure=closureOf(common,fds),lossless=includesAttrs(closure,left)||includesAttrs(closure,right);
    result=lossless?"lossless":"lossy";detail="For a binary decomposition under FDs, the common attributes must determine at least one component.";cells=[cell("Common attributes",common||"∅"),cell("Closure",closure||"∅"),cell("Result",result)];
  }else{
    const projected=[];for(const component of [left,right])for(const s of subsetsOf(component)){const implied=[...closureOf(s,fds)].filter(a=>component.includes(a)&&!s.includes(a)).join("");if(implied)projected.push([s,implied]);}
    const missing=fds.filter(([l,r])=>!includesAttrs(closureOf(l,projected),r));result=missing.length?"not preserved":"preserved";detail="Project implied dependencies into each component, then test whether their union implies every original dependency.";cells=[cell("Original dependencies not implied",missing.map(x=>x.join("->")).join(",")||"none"),cell("Result",result)];
  }
  return {frames:[frame("Split the relation","The two components cover the original attribute set.",[cell("Relation",relation),cell("Left",left),cell("Right",right)]),frame("Check decomposition",detail,cells)],result};
}
function spuriousJoin(input){
  const records=rows(input.rows,3).map(parts=>parts.map(name));
  const unique=new Map(records.map(r=>[r.join(":"),r])),joined=new Map();
  for(const [a,b] of unique.values())for(const [a2,,c] of unique.values())if(a===a2)joined.set([a,b,c].join(":"),[a,b,c]);
  const spurious=[...joined].filter(([key])=>!unique.has(key)).map(([,r])=>r);
  return {frames:[frame("Project AB and AC","Distinct component tuples retain A and one other attribute.",[cell("Original tuples",unique.size)]),frame("Join on A","Without the original B–C pairing, combinations may appear that never existed in the relation.",[cell("Joined tuples",joined.size),cell("Spurious tuples",spurious.map(r=>r.join(":")).join(",")||"none")])],result:spurious.length,rows:spurious};
}
function walOrdering(input){
  const log=integer(input.log,0,1000),page=integer(input.page,0,1000);
  const safe=log<page;
  return {frames:[frame("Track durable ordering","This generic WAL example uses sequence positions: the update log must become durable before its modified data page.",[cell("Log durable at",log),cell("Page durable at",page)]),frame("Check the ordering",safe?"The log is durable before the page.":"The sequence does not establish that the log is durable before the page.",[cell("WAL rule",safe?"holds":"violated")])],result:safe?"holds":"violated"};
}
function checkpointBoundary(input){
  const end=integer(input.end,1,1000),start=integer(input.start,1,end);
  return {frames:[frame("Locate the recovery marker","A generic recovery checkpoint identifies a recovery-related log position; this is not a PostgreSQL checkpoint implementation.",[cell("Recorded recovery start",start),cell("Log end",end)]),frame("Count candidate log records","The simplified example scans sequence positions from the provided recovery start through the log end. Real systems may need additional transaction or dirty-page information.",[cell("Records in range",end-start+1)])],result:end-start+1};
}
function logRecovery(input){
  const mode=option(input.mode,["redo","undo"]),before=integer(input.before,0,1000),after=integer(input.after,0,1000);
  const durable=mode==="redo"?before:after,restored=mode==="redo"?after:before;
  return {frames:[frame("Read crash state",mode==="redo"?"A committed update has a durable log record but its page is still old.":"In this generic undo-logging example, an uncommitted update is present on the page. PostgreSQL MVCC does not use this physical undo algorithm.",[cell("Disk value",durable),cell("Before image",before),cell("After image",after)]),frame("Apply recovery rule",mode==="redo"?"Redo restores the committed after-image.":"Undo restores the before-image for the uncommitted update.",[cell("Recovered value",restored)])],result:restored};
}
function indexAccess(input){
  const mode=option(input.mode,["cluster","secondary","range","hash"]),keys=String(input.keys).trim().split(",").map(v=>integer(v,0,9999));
  if(keys.length<1||keys.length>12||new Set(keys).size!==keys.length)throw Error("Use 1–12 distinct integer keys.");
  const low=integer(input.low,0,9999),high=integer(input.high,low,9999);
  const frames=[frame("Choose an access structure","This is an abstract key-access model. It does not predict the database optimizer, physical page count or wall time.",[cell("Organization",mode),cell("Keys",keys.join(","))])];
  let result,selected;
  if(mode==="hash"){selected=keys.filter(k=>k===low);result=selected.length;frames.push(frame("Probe equality","Hash access locates an equality key; the high bound is irrelevant to this lookup. A hash index offers no key ordering for range traversal.",[cell("Matches",selected.join(",")||"none")]))}
  else {selected=keys.filter(k=>k>=low&&k<=high).sort((a,b)=>a-b);result=selected.length;frames.push(frame("Inspect key interval",mode==="cluster"?"Sorted key locality illustrates clustered organization, without asserting disk pages.":mode==="secondary"?"This secondary-key access returns matching keys independently of the primary row ordering.":"An ordered tree supports continued traversal within a key interval.",[cell("Matching ordered keys",selected.join(",")||"none")]))}
  return {frames,result,rows:selected};
}
function secondaryLookup(input){
  const records=rows(input.rows,2).map(([id,email])=>({id:integer(id),email:name(email)}));
  if(new Set(records.map(x=>x.id)).size!==records.length)throw Error("IDs must be unique.");
  const email=name(input.email),matching=records.filter(x=>x.email===email).map(x=>x.id).sort((a,b)=>a-b);
  return {frames:[frame("Build an illustrative secondary mapping","A secondary email key maps to the underlying row identifiers, regardless of numeric ID order.",records.slice().sort((a,b)=>a.email.localeCompare(b.email)||a.id-b.id).map(r=>cell(r.email,r.id))),frame("Lookup the email","A nonunique secondary key may locate multiple rows.",[cell("Matched IDs",matching.join(",")||"none")])],result:matching.length,rows:matching};
}
function joinStrategy(input){
  const mode=option(input.mode,["nested","hash"]),parents=String(input.parents).trim().split(",").map(v=>integer(v,1,9999));
  if(parents.length>8||new Set(parents).size!==parents.length)throw Error("Use distinct parent IDs.");
  const children=rows(input.children,2).map(([id,parent])=>({id:integer(id,1,9999),parent:integer(parent,1,9999)}));
  if(new Set(children.map(c=>c.id)).size!==children.length)throw Error("Child IDs must be unique.");
  const output=[],frames=[],map=new Map(parents.map(id=>[id,true]));
  if(mode==="nested")for(const id of parents){const matches=children.filter(c=>c.parent===id);output.push(...matches.map(c=>({parent:id,child:c.id})));frames.push(frame("Probe child keys for one parent","The conceptual indexed nested-loop join retrieves matching children for this parent. This model computes equality matches, not actual index cost.",[cell("Parent",id),cell("Matching children",matches.map(c=>c.id).join(",")||"none")]))}
  else {frames.push(frame("Build a hash lookup","Build the abstract lookup from the unique department IDs.",[cell("Keys",parents.join(","))]));for(const c of children){const found=map.has(c.parent);if(found)output.push({parent:c.parent,child:c.id});frames.push(frame("Probe the lookup","Probe the employee department ID; unmatched rows do not enter this inner join.",[cell("Child",c.id),cell("Parent",c.parent),cell("Match",found?"yes":"no")]))}}
  const observed=mode==="nested"?replayPostgresIndexPlan():null;
  if(observed)frames.push(...observed.frames);
  return {frames,result:output.length,rows:output,...(observed?{source:observed.source,observedReplay:observed.observedReplay}:{})};
}
export const dbmsModels={...dbmsPostgresModels,walOrdering,checkpointBoundary,logRecovery,indexAccess,secondaryLookup,joinStrategy,fdClosure,fdCover,fdNormalForm,fdDecomposition,spuriousJoin,gradedEnrollment,relationshipRows,derivedAge,addressParts,enrollmentAnomaly,departmentUpdate,enrollmentKey,keyChoice,identityConstraint,externalProjection,storageAbstraction,logicalIndependence,catalogStatistics,conceptualEnrollment,declaredKeys,dependencyUpdate,schemaChange:input=>relationChange(input,true),relationChange:input=>relationChange(input,false),transactionVisibility,atomicUpsert};
