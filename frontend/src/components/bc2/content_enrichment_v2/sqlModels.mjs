// These model specific public query shapes. Arbitrary SQL uses the isolated runner.
function whole(value,min=-10000,max=10000){
  const n=Number(value);
  if(!String(value).trim()||!Number.isSafeInteger(n)||n<min||n>max)throw Error(`Use whole numbers from ${min} to ${max}.`);
  return n;
}
function compare(a,b){return a<b?-1:a>b?1:0}
function records(text,named=false){
  const entries=String(text).trim()?String(text).split(","):[];
  if(!entries.length||entries.length>12)throw Error("Use 1–12 rows.");
  return entries.map((entry,index)=>{
    const parts=entry.trim().split(":");
    if(parts.length!==3||!/[A-Za-z]/.test(parts[0])||!/^\w{1,12}$/.test(parts[0]))throw Error("Use group:key:value rows separated by commas.");
    const key=named?parts[1].trim():whole(parts[1]);
    if(named&&!/^[A-Za-z ]{1,20}$/.test(key))throw Error("Names must contain 1–20 letters or spaces.");
    return {id:index+1,group:parts[0],key,value:whole(parts[2])};
  });
}
function frame(title,detail,rows){
  const columns=Object.keys(rows[0]??{}).filter(key=>key!=="id");
  const names={group:"Partition",key:"Ordering key",value:"Value",previous:"Previous value",change:"LAG change",total:"Window total",ordinal:"Rank",selected:"Selected",n:"n"};
  return {title,detail,cells:rows.map(row=>({
    label:`Row ${row.id}`,
    value:Object.entries(row).filter(([key])=>key!=="id").map(([key,value])=>`${key}=${value??"NULL"}`).join(" · "),
    active:false,
  })),headers:["Row",...columns.map(key=>names[key]??key)],rows:rows.map(row=>[row.id,...columns.map(key=>row[key]??null)]),rowIds:rows.map(row=>`row-${row.id}`),stage:title};
}
function inspected(value,count){return whole(value,1,count)-1}

function sqlLag(input){
  const rows=records(input.rows).sort((a,b)=>compare(a.group,b.group)||a.key-b.key||a.id-b.id);
  const index=inspected(input.inspect,rows.length),output=[],frames=[];
  let previous=null,group=null;
  for(const row of rows){
    if(row.group!==group){previous=null;group=row.group}
    const change=previous===null?null:row.value-previous;
    output.push({...row,previous,change});
    frames.push(frame("Read predecessor", "LAG reads the previous sales value in this partition. Input position breaks equal-day ties.",structuredClone(output)));
    previous=row.value;
  }
  return {frames,result:output[index].change,rows:output};
}

function sqlWindowFrame(input){
  const rows=records(input.rows).sort((a,b)=>compare(a.group,b.group)||a.key-b.key||a.id-b.id);
  const index=inspected(input.inspect,rows.length),mode=String(input.mode).trim().toUpperCase();
  if(!["ROWS","RANGE"].includes(mode))throw Error("Choose ROWS or RANGE.");
  const output=[],frames=[];
  for(let i=0;i<rows.length;i++){
    const row=rows[i];
    const included=rows.filter((candidate,j)=>candidate.group===row.group&&(mode==="ROWS"?j<=i:candidate.key<=row.key));
    const total=included.reduce((sum,candidate)=>sum+candidate.value,0);
    output.push({...row,total});
    frames.push(frame("Accumulate window",mode==="RANGE"?"RANGE includes every peer with the same ordering key.":"ROWS includes positions through this row, ordered by key and input position.",structuredClone(output)));
  }
  return {frames,result:output[index].total,rows:output};
}

function sqlTopN(input){
  const rows=records(input.rows,true).sort((a,b)=>compare(a.group,b.group)||b.value-a.value||compare(a.key,b.key)||a.id-b.id);
  const n=whole(input.n,1,12),mode=String(input.mode).trim().toUpperCase();
  if(!["ROW_NUMBER","DENSE_RANK"].includes(mode))throw Error("Choose ROW_NUMBER or DENSE_RANK.");
  const output=[],frames=[];
  let group=null,position=0,rank=0,previous=null;
  for(const row of rows){
    if(row.group!==group){group=row.group;position=0;rank=0;previous=null}
    position++;
    if(previous===null||previous!==row.value)rank++;
    const ordinal=mode==="ROW_NUMBER"?position:rank;
    output.push({...row,ordinal,selected:ordinal<=n});
    frames.push(frame("Rank within partition",mode==="ROW_NUMBER"?"Salary descending, then name and input position, gives each person a distinct row number.":"Equal salaries share a dense rank. The next distinct salary advances the rank by one.",structuredClone(output)));
    previous=row.value;
  }
  frames.push(frame("Filter ranked rows",`Keep only ordinals at most ${n} in an outer query.`,output.filter(row=>row.selected)));
  return {frames,result:output.filter(row=>row.selected).length,rows:output};
}

function sqlRecursiveNumbers(input){
  const start=whole(input.start,-32,32),limit=whole(input.limit,-32,32);
  const rows=[{id:1,n:start}],frames=[frame("Anchor row","The anchor is emitted once, even when its value already exceeds the recursive limit.",rows)];
  let current=start;
  while(current<limit){
    current++;
    rows.push({id:rows.length+1,n:current});
    frames.push(frame("Recursive member","The previous row passed n < limit, so it produces n + 1.",structuredClone(rows)));
  }
  frames.push(frame("Stop recursion","The last value fails n < limit and produces no child.",structuredClone(rows)));
  return {frames,result:rows.length,rows};
}

function sqlScalarSubquery(input){
  const raw=String(input.values??"").trim();
  const values=raw?raw.split(",").map(value=>whole(value,-100000,100000)):[];
  if(values.length>12)throw Error("Use at most 12 subquery result rows.");
  const frames=[frame("Run the inner query","A scalar subquery must return exactly one column and at most one row.",values.map((value,index)=>({id:index+1,value})))];
  let result;
  if(values.length===0){
    result=null;
    frames.push(frame("Check scalar cardinality","Zero rows produce a scalar NULL. In a comparison, the result is UNKNOWN, so a WHERE clause does not keep the row.",[{id:1,n:"NULL"}]));
  }else if(values.length===1){
    result=values[0];
    frames.push(frame("Extract the scalar","One row with one column supplies the scalar value.",[{id:1,n:result}]));
  }else{
    result="ERROR: scalar subquery returned more than one row";
    frames.push(frame("Reject multiple rows","A scalar subquery cannot return more than one row; SQL reports a cardinality error.",values.map((value,index)=>({id:index+1,value}))));
  }
  return {frames,result};
}

function sqlInSubquery(input){
  const raw=String(input.values??"").trim();
  const values=raw?raw.split(",").map(value=>value.trim().toUpperCase()==="NULL"?null:whole(value,-100000,100000)):[];
  if(values.length>12)throw Error("Use at most 12 subquery result rows.");
  const candidateRaw=String(input.candidate??"").trim();
  const candidate=candidateRaw.toUpperCase()==="NULL"?null:whole(candidateRaw,-100000,100000);
  const frames=[frame("Read the subquery result","IN compares the candidate with each value in the one-column result; NULL comparisons can be UNKNOWN.",values.map((value,index)=>({id:index+1,value})))];
  let result;
  if(values.length===0){
    result="FALSE";
    frames.push(frame("Check empty membership","No row can match, so IN an empty subquery is FALSE, including when the candidate is NULL.",[{id:1,candidate,value:"empty set",membership:result}]));
  }else if(candidate===null){
    result="UNKNOWN";
    frames.push(frame("Compare NULL candidate","NULL equals no value as TRUE; with a nonempty subquery, membership is UNKNOWN.",[{id:1,candidate:"NULL",value:values.map(value=>value??"NULL").join(", "),membership:result}]));
  }else if(values.includes(candidate)){
    result="TRUE";
    frames.push(frame("Find a matching value",candidate+" matches a non-NULL subquery value, so IN is TRUE.",[{id:1,candidate,value:values.map(value=>value??"NULL").join(", "),membership:result}]));
  }else if(values.includes(null)){
    result="UNKNOWN";
    frames.push(frame("No match, but NULL is present","No value matches, and comparing with a subquery NULL is UNKNOWN; WHERE does not keep this row.",[{id:1,candidate,value:values.map(value=>value??"NULL").join(", "),membership:result}]));
  }else{
    result="FALSE";
    frames.push(frame("No membership match","Every non-NULL value differs from the candidate, so IN is FALSE.",[{id:1,candidate,value:values.join(", "),membership:result}]));
  }
  return {frames,result};
}

function sqlDerivedTable(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 department:employee rows.");
  const alias=String(input.alias??"").trim();
  if(!/^[A-Za-z_][A-Za-z0-9_]{0,15}$/.test(alias))throw Error("Use a simple SQL table alias.");
  const minimum=whole(input.minCount,1,32),groups=new Map();
  for(const entry of entries){
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z][A-Za-z ]{0,19}$/.test(fields[0].trim())||!/^[A-Za-z0-9_-]{1,16}$/.test(fields[1].trim()))throw Error("Use department:employee rows, such as East:e1.");
    const department=fields[0].trim(),employee=fields[1].trim();
    if(!groups.has(department))groups.set(department,[]);
    groups.get(department).push(employee);
  }
  const derived=[...groups].map(([department,employees],index)=>({id:index+1,department,n:employees.length,employees:employees.join(", ")}));
  const kept=derived.filter(row=>row.n>=minimum),frames=[
    frame("Build the derived relation",`The parenthesized GROUP BY query produces relation ${alias}(department, n) before the outer query runs.`,derived),
    frame("Apply the outer filter",`The outer query reads ${alias}.n and keeps groups where n >= ${minimum}.`,kept),
  ];
  return {frames,result:kept.length,rows:derived,derived:kept};
}

function sqlNamedCte(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(",").map(entry=>{const fields=entry.trim().split(":");if(fields.length!==2)throw Error("Use customer:amount rows.");return fields.map(value=>whole(value,-10000,100000))}):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 customer:amount rows.");
  const name=String(input.name??"").trim();
  if(!/^[A-Za-z_][A-Za-z0-9_]{0,15}$/.test(name))throw Error("Use a simple SQL CTE name.");
  const totals=new Map();
  for(const [customer,amount] of entries){
    const old=totals.get(customer)||{sum:0,count:0};
    old.sum+=amount;old.count++;
    if(!Number.isSafeInteger(old.sum))throw Error("Use smaller amounts.");
    totals.set(customer,old);
  }
  const rows=[...totals].map(([customer,total],index)=>({id:index+1,customer,sum:total.sum,orders:total.count}));
  const frames=[
    frame("Name the CTE",`WITH ${name} AS (...) gives the grouped total relation a statement-scoped name. The database may inline or materialize it; this trace makes no physical execution claim.`,rows),
    frame("Select from the CTE",`The outer SELECT reads the logical rows exposed by ${name}.`,rows),
  ];
  return {frames,result:rows.length,rows};
}

function sqlExists(input){
  const customerRaw=String(input.customers??"").trim(),customerValues=customerRaw?customerRaw.split(",").map(value=>whole(value,-10000,10000)):[];
  if(!customerValues.length||customerValues.length>32)throw Error("Use 1–32 customer IDs.");
  if(new Set(customerValues).size!==customerValues.length)throw Error("Customer IDs must be unique.");
  const raw=String(input.orders??"").trim(),entries=raw?raw.split(","):[];
  if(entries.length>32)throw Error("Use at most 32 orders.");
  const mode=String(input.mode??"EXISTS");
  if(!["EXISTS","NOT EXISTS"].includes(mode))throw Error("Choose EXISTS or NOT EXISTS.");
  const orders=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==4)throw Error("Use order-id:customer-id:amount-or-NULL:status rows.");
    const id=whole(fields[0],1,100000),rawCustomer=fields[1].trim(),customer=rawCustomer.toUpperCase()==="NULL"?null:whole(rawCustomer,-10000,10000),rawAmount=fields[2].trim(),amount=rawAmount.toUpperCase()==="NULL"?null:whole(rawAmount,-100000,100000),status=fields[3].trim().toLowerCase();
    if(!["paid","pending","cancelled"].includes(status))throw Error("Use paid, pending, or cancelled order status.");
    if(customer!==null&&!customerValues.includes(customer))throw Error("Each non-NULL order customer ID must reference an input customer.");
    return {id,customer,amount,status};
  });
  if(new Set(orders.map(order=>order.id)).size!==orders.length)throw Error("Order IDs must be unique.");
  const selected=[],frames=[],projection=String(input.selectValue??"1");
  if(!["1","NULL","amount"].includes(projection))throw Error("Choose 1, NULL, or amount for the subquery select list.");
  for(const customer of customerValues){
    const matching=orders.filter(order=>order.customer===customer&&order.status==="paid");
    const qualifies=mode==="NOT EXISTS"?matching.length===0:matching.length>0;
    if(qualifies)selected.push(customer);
    frames.push(frame(`Evaluate ${mode}`,`Customer ${customer}: ${matching.length} paid row(s). ${mode} depends on row presence; SELECT ${projection} does not change the Boolean. NULL order customer IDs do not equal this customer.`,[{id:customer,customer,paidRows:matching.length,exists:qualifies?"TRUE":"FALSE",selected:qualifies?"keep":"filter out"}]));
  }
  frames.push(frame("Return qualifying customers once",`Each outer customer appears at most once under ${mode}; multiple matching orders do not duplicate it.`,selected.map((customer,index)=>({id:index+1,customer}))));
  return {frames,result:selected};
}

function sqlCorrelatedMean(input){
  const raw=String(input.employees??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 employee:department:salary rows.");
  const employees=entries.map((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==3||!/^[A-Za-z0-9_-]{1,16}$/.test(fields[0].trim())||!/^[A-Za-z][A-Za-z ]{0,19}$/.test(fields[1].trim()))throw Error("Use employee:department:salary-or-NULL rows.");
    const id=fields[0].trim(),department=fields[1].trim(),rawSalary=fields[2].trim(),salary=rawSalary.toUpperCase()==="NULL"?null:whole(rawSalary,0,100000);
    return {index:index+1,id,department,salary};
  });
  if(new Set(employees.map(employee=>employee.id)).size!==employees.length)throw Error("Employee IDs must be unique.");
  const means=new Map();
  for(const employee of employees){
    if(employee.salary===null)continue;
    const total=means.get(employee.department)||{sum:0,count:0};
    total.sum+=employee.salary;total.count++;
    means.set(employee.department,total);
  }
  const rows=employees.map(employee=>{
    const total=means.get(employee.department),average=total?total.sum/total.count:null;
    const comparison=employee.salary===null||average===null?"UNKNOWN":employee.salary>average?"TRUE":"FALSE";
    return {id:employee.index,employee:employee.id,department:employee.department,salary:employee.salary,departmentMean:average,comparison};
  });
  const selected=rows.filter(row=>row.comparison==="TRUE").map(row=>row.employee);
  const frames=rows.map(row=>frame("Evaluate correlated mean",row.departmentMean===null?`Employee ${row.employee}: correlated AVG for department ${row.department} is NULL; comparison is UNKNOWN.`:`Employee ${row.employee}: correlated AVG for department ${row.department} is ${row.departmentMean}; ${row.salary} > ${row.departmentMean} is ${row.comparison}.`,[row]));
  frames.push(frame("Keep rows above their department mean","The correlated predicate is evaluated against each employee's own department.",rows.filter(row=>row.comparison==="TRUE")));
  return {frames,result:selected,rows};
}

function sqlAll(input){
  const raw=String(input.values??"").trim(),values=raw?raw.split(",").map(value=>value.trim().toUpperCase()==="NULL"?null:whole(value,-100000,100000)):[];
  if(values.length>32)throw Error("Use at most 32 comparison values.");
  const rawCandidate=String(input.candidate??"").trim(),candidate=rawCandidate.toUpperCase()==="NULL"?null:whole(rawCandidate,-100000,100000);
  const comparisons=values.map(value=>candidate===null||value===null?"UNKNOWN":candidate>value?"TRUE":"FALSE");
  const result=values.length===0?"TRUE":comparisons.includes("FALSE")?"FALSE":comparisons.includes("UNKNOWN")?"UNKNOWN":"TRUE";
  const frames=[frame("Compare against each returned value",values.length===0?"The subquery returns no rows.":`Evaluate ${candidate===null?"NULL":candidate} > each value; NULL comparisons are UNKNOWN.`,values.map((value,index)=>({id:index+1,value:value??"NULL",candidate:candidate??"NULL",comparison:comparisons[index]})))];
  frames.push(frame("Combine ALL truth",values.length===0?"ALL over an empty set is TRUE by vacuous truth.":result==="FALSE"?"At least one comparison is FALSE, so ALL is FALSE.":result==="UNKNOWN"?"No comparison is FALSE, but at least one is UNKNOWN, so ALL is UNKNOWN.":"Every comparison is TRUE, so ALL is TRUE.",[{id:1,candidate:candidate??"NULL",result}]));
  return {frames,result};
}

function sqlSetUnion(input){
  function read(raw,label){
    const text=String(raw??"").trim(),tokens=text?text.split(","):[];
    if(tokens.length>32)throw Error(`Use at most 32 ${label} rows.`);
    return tokens.map(token=>{
      const value=token.trim();
      if(!value)throw Error("Set rows cannot be empty.");
      if(value.toUpperCase()==="NULL")return null;
      if(/^[+-]?[0-9]+$/.test(value))return whole(value,-100000,100000);
      if(/^[A-Za-z0-9_-]{1,24}$/.test(value))return value;
      throw Error("Use integer, short text, or NULL set values.");
    });
  }
  const left=read(input.left,"left"),right=read(input.right,"right"),mode=String(input.mode??"UNION");
  if(!["UNION","UNION ALL","INTERSECT","EXCEPT"].includes(mode))throw Error("Choose UNION, UNION ALL, INTERSECT, or EXCEPT.");
  const keyOf=value=>value===null?"NULL":typeof value+":"+String(value),rightKeys=new Set(right.map(keyOf)),seen=new Set();
  const rows=[];
  if(mode==="UNION ALL"){
    [...left,...right].forEach((value,index)=>rows.push({id:rows.length+1,value,source:index<left.length?"left":"right"}));
  }else{
    left.forEach(value=>{
      const key=keyOf(value),qualifies=mode==="UNION"||(mode==="INTERSECT"&&rightKeys.has(key))||(mode==="EXCEPT"&&!rightKeys.has(key));
      if(qualifies&&!seen.has(key)){
        rows.push({id:rows.length+1,value,source:mode==="INTERSECT"?"both":"input"});
        seen.add(key);
      }
    });
    if(mode==="UNION")right.forEach(value=>{
      const key=keyOf(value);
      if(!seen.has(key)){rows.push({id:rows.length+1,value,source:"right"});seen.add(key)}
    });
  }
  const combined=mode==="UNION ALL"?[...left,...right]:mode==="INTERSECT"?left.filter(value=>rightKeys.has(keyOf(value))):mode==="EXCEPT"?left:[...left,...right];
  const frames=[
    frame("Read compatible inputs",`Read ${left.length} left and ${right.length} right row(s) for ${mode}.`,combined.map((value,index)=>({id:index+1,value:value??"NULL",source:index<left.length?"left":"right"}))),
    frame(mode==="INTERSECT"?"Keep shared distinct rows":mode==="EXCEPT"?"Keep left-only distinct rows":mode==="UNION"?"Remove duplicate rows":"Keep every row",mode==="INTERSECT"?"Keep a value only when it occurs on both sides, then emit it once. NULL is a shared set value when both sides contain NULL.":mode==="EXCEPT"?"Keep each distinct left value that does not occur in the right input; a NULL on the right removes a NULL from the left.":mode==="UNION"?"UNION removes duplicate result rows.":"UNION ALL retains repetitions from both inputs.",rows),
    frame("Inspect the set result","SQL does not guarantee result ordering without ORDER BY.",rows),
  ];
  return {frames,result:rows.length,rows};
}

function sqlPrimaryKey(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 key:value insert attempts.");
  const accepted=[],seen=new Set(),frames=[];
  entries.forEach((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2)throw Error("Use integer-or-NULL-key:value rows.");
    const rawKey=fields[0].trim(),value=fields[1].trim(),key=rawKey.toUpperCase()==="NULL"?null:whole(rawKey,-100000,100000);
    if(!/^[A-Za-z0-9_-]{1,16}$/.test(value))throw Error("Use a short value label.");
    const duplicate=key!==null&&seen.has(key),status=key===null?"REJECT: primary key cannot be NULL":duplicate?"REJECT: duplicate primary key":"ACCEPT";
    if(status==="ACCEPT"){seen.add(key);accepted.push({id:accepted.length+1,key,value})}
    frames.push(frame("Attempt one insert",`Attempt ${index+1} is evaluated independently under standard primary-key rules: ${status}.`,[{id:index+1,key:key??"NULL",value,status}]));
  });
  frames.push(frame("Inspect accepted rows",`${accepted.length} row(s) satisfy the non-NULL, unique key constraint.`,accepted));
  return {frames,result:accepted.length,rows:accepted};
}

function sqlForeignKey(input){
  const rawParents=String(input.parents??"").trim(),parents=rawParents?rawParents.split(",").map(value=>whole(value,-100000,100000)):[];
  if(!parents.length||parents.length>32)throw Error("Use 1–32 non-NULL parent keys.");
  if(new Set(parents).size!==parents.length)throw Error("Referenced parent keys must be unique.");
  const raw=String(input.children??"").trim(),entries=raw?raw.split(","):[];
  if(entries.length>32)throw Error("Use at most 32 child rows.");
  const accepted=[],frames=[];
  entries.forEach((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z0-9_-]{1,16}$/.test(fields[0].trim()))throw Error("Use child-id:parent-key-or-NULL rows.");
    const child=fields[0].trim(),rawParent=fields[1].trim(),parent=rawParent.toUpperCase()==="NULL"?null:whole(rawParent,-100000,100000);
    const valid=parent===null||parents.includes(parent),status=valid?"ACCEPT":"REJECT: referenced parent does not exist";
    if(valid)accepted.push({id:accepted.length+1,child,parent:parent??"NULL",reference:parent===null?"no parent required":"matched parent"});
    frames.push(frame("Check foreign key reference",`Child ${child}: ${parent===null?"NULL is allowed without a parent row":valid?"parent "+parent+" exists":"parent "+parent+" is missing"}; ${status}.`,[{id:index+1,child,parent:parent??"NULL",status}]));
  });
  frames.push(frame("Inspect accepted children",`${accepted.length} child row(s) satisfy the foreign key rule.`,accepted));
  return {frames,result:accepted.length,rows:accepted};
}

function sqlUniqueConstraint(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 row-id:unique-value attempts.");
  const policy=String(input.nullPolicy??"NULLS DISTINCT");
  if(!["NULLS DISTINCT","NULLS NOT DISTINCT"].includes(policy))throw Error("Choose an explicit NULL uniqueness policy.");
  const seen=new Set(),accepted=[],frames=[];
  entries.forEach((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z0-9_-]{1,16}$/.test(fields[0].trim()))throw Error("Use row-id:unique-value-or-NULL rows.");
    const id=fields[0].trim(),rawValue=fields[1].trim(),value=rawValue.toUpperCase()==="NULL"?null:rawValue;
    if(value!==null&&!/^[A-Za-z0-9@._-]{1,40}$/.test(value))throw Error("Use a short unique value or NULL.");
    const key=value===null?"NULL":String(value),duplicate=value===null?policy==="NULLS NOT DISTINCT"&&seen.has(key):seen.has(key);
    if(!duplicate){accepted.push({id:accepted.length+1,row:id,value:value??"NULL"});if(value!==null||policy==="NULLS NOT DISTINCT")seen.add(key)}
    frames.push(frame("Check UNIQUE value",`Row ${id}: ${value===null?"NULL under "+policy:value}; ${duplicate?"REJECT duplicate unique value":"ACCEPT"}.`,[{id:index+1,row:id,value:value??"NULL",policy,status:duplicate?"reject":"accept"}]));
  });
  frames.push(frame("Inspect accepted rows",`${accepted.length} row(s) pass the UNIQUE constraint with explicit policy ${policy}.`,accepted));
  return {frames,result:accepted.length,rows:accepted};
}

function sqlCheckConstraint(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 row-id:price-or-NULL values.");
  const mode=String(input.mode??"CHECK");
  if(!["CHECK","CHECK + NOT NULL"].includes(mode))throw Error("Choose CHECK or CHECK + NOT NULL.");
  const accepted=[],frames=[];
  entries.forEach((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z0-9_-]{1,16}$/.test(fields[0].trim()))throw Error("Use row-id:price-or-NULL values.");
    const id=fields[0].trim(),rawPrice=fields[1].trim(),price=rawPrice.toUpperCase()==="NULL"?null:whole(rawPrice,-100000,100000);
    const check=price===null?"UNKNOWN":price>=0?"TRUE":"FALSE";
    const valid=(check!=="FALSE")&&(mode!=="CHECK + NOT NULL"||price!==null);
    const status=valid?"ACCEPT":check==="FALSE"?"REJECT: CHECK is FALSE":"REJECT: NOT NULL is violated";
    if(valid)accepted.push({id:accepted.length+1,row:id,price:price??"NULL"});
    frames.push(frame("Evaluate CHECK",`Row ${id}: price >= 0 is ${check}. CHECK rejects FALSE and accepts UNKNOWN; ${mode} result: ${status}.`,[{id:index+1,row:id,price:price??"NULL",check,status}]));
  });
  frames.push(frame("Inspect accepted rows",`${accepted.length} row(s) satisfy ${mode}.`,accepted));
  return {frames,result:accepted.length,rows:accepted};
}

function sqlInsertExplicit(input){
  const schema=String(input.schemaColumns??"").split(",").map(value=>value.trim()),columns=String(input.columns??"").split(",").map(value=>value.trim()),rawValues=String(input.values??"").trim(),tokens=rawValues?rawValues.split(",").map(value=>value.trim()):[];
  const allowed=new Set(["id","name","price"]);
  if(schema.length!==3||new Set(schema).size!==schema.length||schema.some(name=>!allowed.has(name)))throw Error("Schema columns must be id, name, and price in any order.");
  if(!columns.length||columns.some(name=>!allowed.has(name)))throw Error("Use explicit id, name, or price columns.");
  if(new Set(columns).size!==columns.length)throw Error("Explicit insert columns must be unique.");
  if(tokens.length!==columns.length)throw Error("Provide one value for each explicit column.");
  const row={id:null,name:null,price:null};
  columns.forEach((column,index)=>{
    const token=tokens[index];
    if(token.toUpperCase()==="NULL"){row[column]=null;return}
    if(column==="id"||column==="price"){
      row[column]=whole(token,-100000,100000);
      return;
    }
    if(!/^[A-Za-z][A-Za-z0-9 _-]{0,31}$/.test(token))throw Error("Use a short product name.");
    row[column]=token;
  });
  if(row.id===null||row.name===null)throw Error("This example requires explicit id and name values.");
  const stored=schema.map(column=>({column,value:row[column]}));
  const frames=[
    frame("Map values by explicit column list",`Each value maps to the column at the same position in (${columns.join(", ")}), independent of schema order (${schema.join(", ")}).`,columns.map((column,index)=>({id:index+1,column,value:row[column]??"NULL"}))),
    frame("Store the inserted row","The resulting row is shown by named columns; positional table order is not used to interpret the VALUES list.",stored.map((item,index)=>({id:index+1,column:item.column,value:item.value??"NULL"}))),
  ];
  return {frames,result:1,rows:[row]};
}

function sqlUpdate(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 id:price rows.");
  const rows=entries.map((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2)throw Error("Use id:price rows.");
    return {id:whole(fields[0],-100000,100000),price:whole(fields[1],-100000,100000),order:index+1};
  });
  if(new Set(rows.map(row=>row.id)).size!==rows.length)throw Error("Row IDs must be unique.");
  const target=String(input.whereId??"").trim(),all=target.toUpperCase()==="ALL",targetId=all?null:whole(target,-100000,100000),nextPrice=whole(input.newPrice,-100000,100000);
  const updated=rows.map(row=>({...row,updated:all||row.id===targetId,previousPrice:row.price,price:all||row.id===targetId?nextPrice:row.price}));
  const affected=updated.filter(row=>row.updated),statement=all?"No WHERE clause; every row is targeted.":`WHERE id = ${targetId}; only matching rows are targeted.`;
  const frames=[
    frame("Choose UPDATE targets",statement,updated.map(row=>({id:row.order,rowId:row.id,oldPrice:row.previousPrice,target:row.updated?"yes":"no"}))),
    frame("Apply SET price",affected.length?`Set price to ${nextPrice} on ${affected.length} matching row(s).`:"No row matches the WHERE condition; zero rows change.",updated.map(row=>({id:row.order,rowId:row.id,price:row.price,changed:row.updated?"yes":"no"}))),
  ];
  return {frames,result:affected.length,rows:updated};
}

function sqlDelete(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 id:value rows.");
  const rows=entries.map((entry,index)=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z0-9_-]{1,24}$/.test(fields[1].trim()))throw Error("Use id:value rows.");
    return {id:whole(fields[0],-100000,100000),value:fields[1].trim(),order:index+1};
  });
  if(new Set(rows.map(row=>row.id)).size!==rows.length)throw Error("Row IDs must be unique.");
  const target=String(input.whereId??"").trim(),all=target.toUpperCase()==="ALL",targetId=all?null:whole(target,-100000,100000);
  const deleted=rows.filter(row=>all||row.id===targetId),remaining=rows.filter(row=>!all&&row.id!==targetId);
  const statement=all?"No WHERE clause; every row is targeted.":`WHERE id = ${targetId}; only matching rows are targeted.`;
  const frames=[
    frame("Choose DELETE targets",statement,rows.map(row=>({id:row.order,rowId:row.id,value:row.value,action:deleted.includes(row)?"delete":"keep"}))),
    frame("Apply DELETE",deleted.length?`Remove ${deleted.length} matching row(s).`:"No row matches the WHERE condition; zero rows are removed.",remaining.map(row=>({id:row.order,rowId:row.id,value:row.value}))),
  ];
  return {frames,result:deleted.length,rows:remaining,deleted};
}

function sqlCreateTable(input){
  const table=String(input.tableName??"").trim(),raw=String(input.columns??"").trim(),entries=raw?raw.split(","):[];
  if(!/^[A-Za-z_][A-Za-z0-9_]{0,23}$/.test(table))throw Error("Use a simple table name.");
  if(!entries.length||entries.length>8)throw Error("Declare 1–8 columns.");
  const columns=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==3||!/^[A-Za-z_][A-Za-z0-9_]{0,23}$/.test(fields[0].trim()))throw Error("Use column:type:constraint declarations.");
    const name=fields[0].trim(),type=fields[1].trim().toUpperCase(),constraint=fields[2].trim().toUpperCase();
    if(!["INTEGER","VARCHAR(50)","TEXT"].includes(type))throw Error("Use INTEGER, VARCHAR(50), or TEXT types.");
    if(!["PRIMARY KEY","NOT NULL","NONE"].includes(constraint))throw Error("Use PRIMARY KEY, NOT NULL, or NONE constraint.");
    return {name,type,constraint};
  });
  if(new Set(columns.map(column=>column.name)).size!==columns.length)throw Error("Column names must be unique.");
  if(columns.filter(column=>column.constraint==="PRIMARY KEY").length>1)throw Error("This example allows one primary key.");
  const primary=columns.find(column=>column.constraint==="PRIMARY KEY");
  const frames=[
    frame("Declare relation schema",`CREATE TABLE ${table} declares columns, types and constraints. It defines structure, not row data.`,columns.map((column,index)=>({id:index+1,column:column.name,type:column.type,constraint:column.constraint}))),
    frame("Inspect the new table",`Table ${table} exists with ${columns.length} declared column(s) and zero rows.`,[]),
  ];
  return {frames,result:0,rows:[],schema:{table,columns,primaryKey:primary?.name??null}};
}

function sqlTransactionDecision(input){
  const raw=String(input.accounts??"").trim(),entries=raw?raw.split(","):[];
  if(entries.length<2||entries.length>12)throw Error("Use 2–12 account:balance rows.");
  const accounts=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z][A-Za-z0-9_-]{0,15}$/.test(fields[0].trim()))throw Error("Use account:balance rows.");
    return {account:fields[0].trim(),balance:whole(fields[1],0,1000000)};
  });
  if(new Set(accounts.map(row=>row.account)).size!==accounts.length)throw Error("Account names must be unique.");
  const from=String(input.from??"").trim(),to=String(input.to??"").trim(),amount=whole(input.amount,1,1000000),decision=String(input.decision??"COMMIT");
  if(!["COMMIT","ROLLBACK"].includes(decision))throw Error("Choose COMMIT or ROLLBACK.");
  if(from===to)throw Error("Choose two different accounts.");
  const debit=accounts.find(row=>row.account===from),credit=accounts.find(row=>row.account===to);
  if(!debit||!credit)throw Error("Both transfer accounts must exist.");
  if(debit.balance<amount)throw Error("The debit cannot exceed the source balance.");
  const debitStage=accounts.map(row=>({...row,balance:row.account===from?row.balance-amount:row.balance}));
  const staged=debitStage.map(row=>({...row,balance:row.account===to?row.balance+amount:row.balance}));
  const fail=String(input.failAfterDebit??"false");
  if(!["true","false"].includes(fail))throw Error("Choose true or false for simulated credit failure.");
  const failed=fail==="true",finalDecision=failed?"ROLLBACK":decision;
  const final=finalDecision==="COMMIT"?staged:accounts.map(row=>({...row}));
  const snapshot=list=>list.map((row,index)=>({id:index+1,account:row.account,balance:row.balance}));
  const frames=[
    frame("Begin transaction","Start with the visible account balances. This is a teaching-state model, not a database transaction.",snapshot(accounts)),
    frame("Stage debit",`Pending debit of ${amount} from ${from}; committed state is unchanged so far.`,snapshot(debitStage)),
  ];
  if(failed){
    frames.push(frame("Credit write fails","The second write fails after the debit is staged. The transaction rolls back so no partial transfer is committed.",snapshot(debitStage)));
    frames.push(frame("ROLLBACK","Discard every staged write in this transaction; opening balances remain.",snapshot(final)));
  }else{
    frames.push(frame("Stage credit",`Pending credit of ${amount} to ${to}; both writes are ready for the transaction decision.`,snapshot(staged)));
    frames.push(frame(finalDecision,`The transaction is ${finalDecision==="COMMIT"?"committed in this teaching model":"rolled back in this teaching model"}. No real database durability or concurrency behavior is simulated.`,snapshot(final)));
  }
  return {frames,result:finalDecision,rows:final};
}

function sqlSavepoint(input){
  const raw=String(input.accounts??"").trim(),entries=raw?raw.split(","):[];
  if(entries.length<3||entries.length>12)throw Error("Use 3–12 account:balance rows.");
  const accounts=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2||!/^[A-Za-z][A-Za-z0-9_-]{0,15}$/.test(fields[0].trim()))throw Error("Use account:balance rows.");
    return {account:fields[0].trim(),balance:whole(fields[1],0,1000000)};
  });
  if(new Set(accounts.map(row=>row.account)).size!==accounts.length)throw Error("Account names must be unique.");
  function transfer(state,from,to,amountValue){
    const amount=whole(amountValue,1,1000000),source=state.find(row=>row.account===String(from).trim()),target=state.find(row=>row.account===String(to).trim());
    if(!source||!target||source===target)throw Error("Each transfer needs two different existing accounts.");
    if(source.balance<amount)throw Error("A transfer cannot exceed the source balance.");
    return state.map(row=>({...row,balance:row.account===source.account?row.balance-amount:row.account===target.account?row.balance+amount:row.balance}));
  }
  const snapshot=state=>state.map((row,index)=>({id:index+1,account:row.account,balance:row.balance}));
  const beforeSavepoint=transfer(accounts,input.firstFrom,input.firstTo,input.firstAmount);
  const afterOptional=transfer(beforeSavepoint,input.optionalFrom,input.optionalTo,input.optionalAmount);
  const restored=beforeSavepoint.map(row=>({...row}));
  const frames=[
    frame("Stage earlier work","The first transfer is pending in the outer transaction.",snapshot(beforeSavepoint)),
    frame("Create SAVEPOINT s","Record the current pending state so later work can be undone to this point.",snapshot(beforeSavepoint)),
    frame("Stage optional work","A second transfer changes the pending state after the savepoint.",snapshot(afterOptional)),
    frame("ROLLBACK TO SAVEPOINT s","Discard changes after s. Earlier pending work remains; the outer transaction is still open and uncommitted.",snapshot(restored)),
  ];
  return {frames,result:"ROLLED BACK TO SAVEPOINT",rows:restored};
}

function sqlIndexPrefix(input){
  const keys=String(input.keys??"").split(",").map(value=>value.trim());
  if(keys.length<2||keys.length>4||keys.some(key=>!/^[A-Za-z_][A-Za-z0-9_]{0,23}$/.test(key))||new Set(keys).size!==keys.length)throw Error("Use 2–4 distinct index column names.");
  const shape=String(input.predicate??"");
  if(!["leading-and-next-range","leading-only","second-only"].includes(shape))throw Error("Choose a supported predicate shape.");
  const usable=shape==="leading-and-next-range"?2:shape==="leading-only"?1:0;
  const frames=[
    frame("Read composite index order",`B-tree key order is lexicographic: ${keys.join(" → ")}.`,keys.map((key,index)=>({id:index+1,position:index+1,key}))),
    frame("Check leading prefix",shape==="leading-and-next-range"?`Equality on ${keys[0]} followed by a range on ${keys[1]} constrains the first two key positions structurally.`:shape==="leading-only"?`Equality on leading key ${keys[0]} constrains the first key position.`:`A predicate on ${keys[1]} without a condition on leading key ${keys[0]} does not form a leftmost prefix seek.`,[{id:1,shape,usablePrefixKeys:usable}]),
    frame("Scope the conclusion","This is structural key-prefix reasoning only. The optimizer's actual plan and cost require a DBMS, statistics and EXPLAIN.",[{id:1,usablePrefixKeys:usable}]),
  ];
  return {frames,result:usable,usablePrefixKeys:usable};
}

function sqlIndexMaintenance(input){
  const count=whole(input.indexCount,0,8),operation=String(input.operation??"");
  if(!["INSERT","DELETE","UPDATE INDEXED COLUMN","UPDATE NON-INDEXED COLUMN"].includes(operation))throw Error("Choose an INSERT, DELETE, or indexed/non-indexed UPDATE.");
  const maintained=operation==="INSERT"||operation==="DELETE"?count:operation==="UPDATE INDEXED COLUMN"?Math.min(1,count):0;
  const structures=Array.from({length:count},(_,index)=>({id:index+1,index:`secondary-${index+1}`,storage:"additional structure",maintenance:index<maintained?"maintained":"not changed"}));
  const frames=[
    frame("Count secondary structures",`${count} secondary index structure(s) require storage. This count is not a byte or performance estimate.`,structures),
    frame("Trace mutation maintenance",operation==="INSERT"||operation==="DELETE"?`${operation} adds or removes an entry in each secondary index.`:operation==="UPDATE INDEXED COLUMN"?`The scenario changes a column covered by one secondary index; other indexes are unchanged.`:`The scenario changes no indexed column, so secondary index entries are unchanged.`,structures),
    frame("Read/write tradeoff","An index can help suitable reads, while adding storage and mutation work. No actual query plan or runtime cost is predicted.",structures),
  ];
  return {frames,result:maintained,rows:structures};
}

function sqlExplainSemantics(input){
  const command=String(input.command??"EXPLAIN");
  if(!["EXPLAIN","EXPLAIN ANALYZE"].includes(command))throw Error("Choose EXPLAIN or EXPLAIN ANALYZE.");
  const analyzes=command==="EXPLAIN ANALYZE",result=analyzes?"EXECUTES QUERY; REQUIRES LIVE DB":"PLANNED STRATEGY ONLY";
  const frames=[
    frame("Choose inspection command",`${command} requests plan information. Exact syntax and support vary by DBMS.`,[{id:1,command}]),
    frame(analyzes?"Execution behavior":"Plan behavior",analyzes?"EXPLAIN ANALYZE executes the statement in supporting DBMSs and reports observed information; this teaching model does not execute it.":"EXPLAIN requests a planned strategy; it does not provide this model with a real plan.",[{id:1,behavior:result}]),
    frame("Avoid invented plan evidence","Actual operators, estimates, runtime and row counts require the target DBMS and its EXPLAIN output.",[{id:1,plan:"not fetched"}]),
  ];
  return {frames,result};
}


function sqlSargableRange(input){
  const column=String(input.column??"").trim(),shape=String(input.shape??"");
  if(!/^[A-Za-z_][A-Za-z0-9_]{0,23}$/.test(column))throw Error("Use a simple timestamp column name.");
  if(!["DIRECT RANGE","WRAPPED FUNCTION"].includes(shape))throw Error("Choose direct range or wrapped function.");
  const result=shape==="DIRECT RANGE"?"DIRECT RANGE SHAPE":"WRAPPED COLUMN FUNCTION";
  const predicate=shape==="DIRECT RANGE"?column+" >= start AND "+column+" < end":"DATE("+column+") = day";
  const frames=[
    frame("Read equivalent filter intent","Filter rows in one day-sized timestamp interval; the exact timezone/day boundaries must match the application.",[{id:1,column,shape}]),
    frame("Inspect predicate shape",predicate+". A direct half-open range is generally more amenable to an ordinary index than wrapping the indexed column.",[{id:1,predicate,result}]),
    frame("Avoid claiming a plan","Index use remains optimizer- and DBMS-dependent; verify with the target system's EXPLAIN output.",[{id:1,plan:"not fetched"}]),
  ];
  return {frames,result};
}

function sqlRankPeers(input){
  const raw=String(input.rows??"").trim(),entries=raw?raw.split(","):[];
  if(!entries.length||entries.length>32)throw Error("Use 1–32 order-id:amount-or-NULL rows.");
  const mode=String(input.mode??"RANK");
  if(!["RANK","DENSE_RANK","ROW_NUMBER"].includes(mode))throw Error("Choose RANK, DENSE_RANK, or ROW_NUMBER.");
  const parsed=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2)throw Error("Use order-id:amount-or-NULL rows.");
    const id=whole(fields[0],1,100000),value=fields[1].trim(),amount=value.toUpperCase()==="NULL"?null:whole(value,-100000,100000);
    return {id,amount};
  });
  if(new Set(parsed.map(row=>row.id)).size!==parsed.length)throw Error("Order IDs must be unique.");
  const order=parsed.filter(row=>row.amount!==null).sort((a,b)=>(mode==="ROW_NUMBER"?a.amount-b.amount:b.amount-a.amount)||a.id-b.id);
  let lastAmount=null,currentRank=0,denseRank=0;
  const traced=order.map((row,index)=>{
    if(index===0||row.amount!==lastAmount){currentRank=index+1;denseRank++}
    lastAmount=row.amount;
    return {...row,rank:mode==="ROW_NUMBER"?index+1:mode==="RANK"?currentRank:denseRank};
  });
  const ranked=traced.slice().sort((a,b)=>a.id-b.id);
  const inspect=whole(input.inspectId,1,100000),selected=ranked.find(row=>row.id===inspect);
  const trace=traced.map((row,index)=>({id:index+1,orderId:row.id,amount:row.amount,rank:row.rank}));
  const frames=[
    frame("Calculate "+mode,mode==="RANK"?"Peers share rank and the next rank skips occupied positions.":mode==="DENSE_RANK"?"Peers share rank and each new amount advances by one, without gaps.":"ROW_NUMBER gives every row a distinct position; the ID tie-breaker makes equal amounts deterministic.",trace),
    frame("Order output by ID","The outer result is sorted by order ID, independently of the ordering used to calculate rank.",ranked),
  ];
  return {frames,result:selected?.rank??null,rows:ranked};
}

function sqlActiveUsersView(input){
  const entries=String(input.rows??"").trim().split(",");
  if(!entries.length||entries.length>32)throw Error("Use 1–32 id:active rows.");
  const rows=entries.map(entry=>{
    const fields=entry.trim().split(":");
    if(fields.length!==2)throw Error("Use id:active rows with active 0, 1, or NULL.");
    const id=whole(fields[0],1,100000),flag=fields[1].trim().toUpperCase();
    if(!["0","1","NULL"].includes(flag))throw Error("Use active 0, 1, or NULL.");
    return {id,active:flag==="NULL"?null:Number(flag)};
  });
  if(new Set(rows.map(row=>row.id)).size!==rows.length)throw Error("User IDs must be unique.");
  const selected=rows.filter(row=>row.active===1).map(row=>({id:row.id}));
  return {frames:[
    frame("Read base rows","The users table contains the active flag; NULL does not satisfy active = 1.",rows),
    frame("Read the view","The view stores SELECT id FROM users WHERE active = 1. Re-evaluating it reflects current base rows; ordering is unspecified without ORDER BY.",selected)
  ],result:selected.length,rows:selected};
}

export const sqlModels={sqlActiveUsersView,sqlLag,sqlWindowFrame,sqlTopN,sqlRecursiveNumbers,sqlScalarSubquery,sqlInSubquery,sqlDerivedTable,sqlNamedCte,sqlExists,sqlCorrelatedMean,sqlAll,sqlSetUnion,sqlPrimaryKey,sqlForeignKey,sqlUniqueConstraint,sqlCheckConstraint,sqlInsertExplicit,sqlUpdate,sqlDelete,sqlCreateTable,sqlTransactionDecision,sqlSavepoint,sqlIndexPrefix,sqlIndexMaintenance,sqlExplainSemantics,sqlSargableRange,sqlRankPeers};
