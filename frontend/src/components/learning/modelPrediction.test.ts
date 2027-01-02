import {expect,it} from "vitest";
import {capabilityProfiles} from "./teachingCapabilityRegistry";
import {runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {displayPrediction,predictionMatches,projectPrediction} from "./modelPrediction";

it("every existing registered profile has a meaningful initial prediction result",()=>{
 for(const [id,profile] of Object.entries(capabilityProfiles())){
  const model=runLab(profile.engine,Object.fromEntries(profile.fields.map(field=>[field.key,field.initial])));
  const result=projectPrediction(model,profile.predictionProjection);
  expect(displayPrediction(result),id).not.toContain("[object Object]");
  expect(predictionMatches(displayPrediction(result),result),id).toBe(true);
 }
});
it("compares lists by actual values, accepts whitespace, and rejects wrong shapes",()=>{
 expect(predictionMatches("[260, 4]",[260,4])).toBe(true);
 expect(predictionMatches("260,4",[260,4])).toBe(true);
 expect(predictionMatches("4,260",[260,4])).toBe(false);
 expect(predictionMatches("[]",[])).toBe(true);
 expect(predictionMatches(" ",[])).toBe(false);
 expect(predictionMatches("[null, 2]",[null,2])).toBe(true);
 expect(predictionMatches("null",null)).toBe(true);
});
it("projects the exact structured results the student was asked to predict",()=>{
 expect(projectPrediction({result:{sum:260,stored:4}},"promoted-and-stored")).toEqual([260,4]);
 expect(projectPrediction({result:{plans:[{breakEvenUnits:30},{breakEvenUnits:null}]}},"break-even-units")).toEqual([30,null]);
 expect(projectPrediction({result:{requested:0,yielded:[],stopIteration:false}},"last-iterator-request")).toBe("No requests");
 expect(projectPrediction({result:{requested:2,yielded:[4,7],stopIteration:false}},"last-iterator-request")).toBe(7);
 expect(projectPrediction({result:{requested:3,yielded:[4,7],stopIteration:true}},"last-iterator-request")).toBe("StopIteration");
 expect(projectPrediction({result:[[3,3,22]]},"group-keys")).toEqual([3]);
 expect(projectPrediction({result:[[[1,2],[1,2]],[[2,1],[2,1]]]},"composite-join-keys")).toEqual(["1:2","2:1"]);
 expect(projectPrediction({result:null},"acyclic")).toBe("no");
 expect(()=>projectPrediction({result:{unknown:true}})).toThrow(/supported prediction/);
});


it("keeps every matching child row in a one-to-many join",()=>{
 const left=[1,2,3],right=[1,1,1,2];
 const model=runLab("sqlJoin",{left:left.join(","),right:right.join(","),mode:"INNER"});
 const oracle=left.flatMap(parent=>right.filter(child=>child===parent).map(child=>[parent,child]));
 expect(model.result).toEqual(oracle);
 expect(oracle).toEqual([[1,1],[1,1],[1,1],[2,2]]);
 expect(projectPrediction(model,"join-row-count")).toBe(4);
});


it("assigns scores to half-open join ranges with unmatched boundaries excluded",()=>{
 const model=runLab("sqlJoin",{
  left:"49,50,59,60,75",
  right:"50:60,60:75",
  predicate:"range",
  mode:"INNER",
 });
 expect(model.result).toEqual([[50,[50,60]],[59,[50,60]],[60,[60,75]]]);
 expect(projectPrediction(model,"group-keys")).toEqual([50,59,60]);
 expect(model.frames[1].detail).toContain("score >= low and < high");
});


it("compares relationship matching with the larger Cartesian product",()=>{
 const values={left:"1,2,3",right:"1,1,3,4"};
 const inner=runLab("sqlJoin",{...values,mode:"INNER"});
 const cross=runLab("sqlJoin",{...values,mode:"CROSS"});
 const oracle=values.left.split(",").map(Number).flatMap(customer=>
  values.right.split(",").map(Number).filter(orderCustomer=>orderCustomer===customer).map(orderCustomer=>[customer,orderCustomer]));
 expect(inner.result).toEqual(oracle);
 expect(projectPrediction(inner,"join-row-count")).toBe(3);
 expect(cross.result).toHaveLength(12);
 expect(projectPrediction(cross,"join-row-count")).toBe(12);
});


it("keeps every left customer and marks missing orders NULL",()=>{
 const model=runLab("sqlJoin",{left:"1,2,3",right:"1,1,3",mode:"LEFT"});
 expect(model.result).toEqual([[1,1],[1,1],[2,null],[3,3]]);
 expect(projectPrediction(model,"join-row-count")).toBe(4);
 expect(model.frames.at(-1).rows).toContainEqual([2,null]);
});


it("keeps left rows when right-side status and amount ON conditions reject orders",()=>{
 const model=runLab("sqlJoin",{
  left:"1,2,3,4",
  right:"1:80:paid,1:NULL:pending,2:20:paid,4:80:paid",
  onStatus:"paid",
  minimumRightAmount:"50",
  mode:"LEFT",
 });
 expect(model.frames[0].title).toBe("ON");
 expect(model.result).toEqual([[1,[1,80,"paid"]],[2,null],[3,null],[4,[4,80,"paid"]]]);
 expect(projectPrediction(model,"join-row-count")).toBe(4);
 expect(model.frames[0].rows).toEqual([
  [1,80,"paid","keep match"],
  [1,null,"pending","filter out"],
  [2,20,"paid","filter out"],
  [4,80,"paid","keep match"],
 ]);
});


it("shows a null-rejecting WHERE after LEFT JOIN and removes unmatched customers",()=>{
 const values={
  left:"1,2,3,4",
  right:"1:80:paid,1:NULL:pending,2:20:paid,4:80:paid",
  onStatus:"paid",
  minimumRightAmount:"50",
  mode:"LEFT",
 };
 const where=runLab("sqlJoin",{...values,filterPlacement:"WHERE"});
 const on=runLab("sqlJoin",{...values,filterPlacement:"ON"});
 expect(where.frames[0].title).toBe("WHERE candidates");
 expect(where.frames.find(frame=>frame.title==="Apply WHERE")?.detail).toContain("Unmatched left rows and NULL amounts are not TRUE.");
 expect(where.result).toEqual([[1,[1,80,"paid"]],[4,[4,80,"paid"]]]);
 expect(projectPrediction(where,"join-row-count")).toBe(2);
 expect(on.result).toEqual([[1,[1,80,"paid"]],[2,null],[3,null],[4,[4,80,"paid"]]]);
 expect(projectPrediction(on,"join-row-count")).toBe(4);
});


it("selects only unmatched left rows with WHERE right-key IS NULL",()=>{
 const model=runLab("sqlJoin",{
  left:"1,2,3,4",
  right:"1,1,2,4",
  mode:"LEFT",
  filterPlacement:"WHERE",
  whereRightIsNull:"true",
 });
 expect(model.result).toEqual([[3,null]]);
 expect(projectPrediction(model,"group-keys")).toEqual([3]);
 expect(model.frames.some(frame=>frame.detail.includes("non-null right key IS NULL"))).toBe(true);
 expect(()=>runLab("sqlJoin",{left:"1",right:"1",mode:"LEFT",whereRightIsNull:"true"})).toThrow("Right-key IS NULL requires a WHERE filter");
});


it("joins employee and manager roles from one employees table",()=>{
 const model=runLab("sqlJoin",{
  employees:"1:NULL:Asha,2:1:Ben,3:1:Chen,4:NULL:Dev",
  mode:"LEFT",
 });
 expect(model.result).toEqual([
  [[1,"Asha"],null],
  [[2,"Ben"],[1,"Asha"]],
  [[3,"Chen"],[1,"Asha"]],
  [[4,"Dev"],null],
 ]);
 expect(projectPrediction(model,"self-join-reporting-ids")).toEqual([2,3]);
});


it("forms each ordered pair in a 3 by 4 CROSS JOIN",()=>{
 const colors=["red","blue","green"],sizes=["S","M","L","XL"];
 const model=runLab("sqlJoin",{left:colors.join(","),right:sizes.join(","),mode:"CROSS"});
 const oracle=colors.flatMap(color=>sizes.map(size=>[color,size]));
 expect(model.result).toEqual(oracle);
 expect(model.result).toHaveLength(12);
 expect(projectPrediction(model,"join-row-count")).toBe(12);
});


it("preserves matched and unmatched records from both sides of a FULL JOIN",()=>{
 const model=runLab("sqlJoin",{left:"A,B,C",right:"B,C,D",mode:"FULL"});
 expect(model.result).toEqual([["A",null],["B","B"],["C","C"],[null,"D"]]);
 expect(projectPrediction(model,"join-row-count")).toBe(4);
});


it("preserves every right-side customer and null-extends missing orders",()=>{
 const model=runLab("sqlJoin",{left:"1,1,3",right:"1,2,3,4",mode:"RIGHT"});
 expect(model.result).toEqual([[1,1],[1,1],[3,3],[null,2],[null,4]]);
 expect(projectPrediction(model,"join-row-count")).toBe(5);
 expect(model.result.filter(([,customer])=>customer!==null).map(([,customer])=>customer)).toContain(2);
 expect(model.result.filter(([order])=>order===null).map(([,customer])=>customer)).toEqual([2,4]);
});


it("models scalar subquery zero, one, and multiple row cardinality",()=>{
 const empty=runLab("sqlScalarSubquery",{values:""});
 expect(empty.result).toBeNull();
 expect(projectPrediction(empty,"scalar-subquery-result")).toBeNull();
 expect(empty.frames.at(-1).detail).toContain("UNKNOWN");
 const one=runLab("sqlScalarSubquery",{values:"42"});
 expect(one.result).toBe(42);
 expect(projectPrediction(one,"scalar-subquery-result")).toBe(42);
 const many=runLab("sqlScalarSubquery",{values:"42,43"});
 expect(many.result).toBe("ERROR: scalar subquery returned more than one row");
 expect(many.frames.at(-1).detail).toContain("cannot return more than one row");
 expect(()=>runLab("sqlScalarSubquery",{values:Array(13).fill("1").join(",")})).toThrow("Use at most 12 subquery result rows.");
});


it("models SQL IN subquery TRUE, FALSE, and UNKNOWN including NULL",()=>{
 const run=(candidate,values)=>runLab("sqlInSubquery",{candidate,values});
 expect(projectPrediction(run("7","2,7,NULL"),"in-subquery-truth")).toBe("TRUE");
 expect(run("7","2,7,NULL").result).toBe("TRUE");
 expect(run("7","2,NULL").result).toBe("UNKNOWN");
 expect(run("7","2,3").result).toBe("FALSE");
 expect(run("NULL","2,3").result).toBe("UNKNOWN");
 expect(run("NULL","").result).toBe("FALSE");
 expect(run("7","").result).toBe("FALSE");
 expect(()=>run("7",Array(13).fill("1").join(","))).toThrow("Use at most 12 subquery result rows.");
});


it("builds a grouped derived table before applying the outer query",()=>{
 const model=runLab("sqlDerivedTable",{rows:"East:e1,East:e2,West:w1,North:n1,North:n2,North:n3",alias:"d",minCount:"2"});
 expect(model.rows.map(({department,n})=>[department,n])).toEqual([["East",2],["West",1],["North",3]]);
 expect(model.derived.map(({department,n})=>[department,n])).toEqual([["East",2],["North",3]]);
 expect(model.result).toBe(2);
 expect(model.frames[0].detail).toContain("relation d(department, n)");
 expect(()=>runLab("sqlDerivedTable",{rows:"East:e1",alias:"d; DROP TABLE x",minCount:"1"})).toThrow("simple SQL table alias");
});


it("names grouped totals in a CTE and reads the logical rows",()=>{
 const model=runLab("sqlNamedCte",{rows:"1:120,2:40,1:30,3:80",name:"totals"});
 expect(model.rows.map(({customer,sum,orders})=>[customer,sum,orders])).toEqual([[1,150,2],[2,40,1],[3,80,1]]);
 expect(projectPrediction(model,"cte-row-count")).toBe(3);
 expect(model.frames[0].detail).toContain("may inline or materialize");
 expect(()=>runLab("sqlNamedCte",{rows:"1:2",name:"x;drop"})).toThrow("simple SQL CTE name");
});


it("keeps each customer once when any paid order exists regardless of select list",()=>{
 const input={customers:"1,2,3,4",orders:"10:1:80:paid,11:1:NULL:pending,12:2:20:paid,13:4:80:paid"};
 const selectOne=runLab("sqlExists",{...input,selectValue:"1"});
 const selectNull=runLab("sqlExists",{...input,selectValue:"NULL"});
 const selectAmount=runLab("sqlExists",{...input,selectValue:"amount"});
 expect(selectOne.result).toEqual([1,2,4]);
 expect(selectNull.result).toEqual(selectOne.result);
 expect(selectAmount.result).toEqual(selectOne.result);
 expect(projectPrediction(selectOne,"exists-customer-ids")).toEqual([1,2,4]);
 expect(selectOne.frames.at(-1).detail).toContain("at most once");
});


it("finds customers with no correlated paid order and ignores NULL child keys",()=>{
 const model=runLab("sqlExists",{customers:"1,2,3,4",orders:"10:1:80:paid,11:1:NULL:pending,12:2:20:paid,13:4:80:paid,14:NULL:10:paid",selectValue:"1",mode:"NOT EXISTS"});
 expect(model.result).toEqual([3]);
 expect(projectPrediction(model,"exists-customer-ids")).toEqual([3]);
 const allNoMatch=runLab("sqlExists",{customers:"2,3",orders:"10:NULL:80:paid",selectValue:"NULL",mode:"NOT EXISTS"});
 expect(allNoMatch.result).toEqual([2,3]);
});


it("compares employees to their own department mean with SQL NULL behavior",()=>{
 const model=runLab("sqlCorrelatedMean",{employees:"e1:A:100,e2:A:200,e3:B:50,e4:B:150,e5:C:NULL,e6:C:NULL"});
 expect(model.result).toEqual(["e2","e4"]);
 expect(model.rows.map(({employee,departmentMean,comparison})=>[employee,departmentMean,comparison])).toEqual([
  ["e1",150,"FALSE"],["e2",150,"TRUE"],["e3",100,"FALSE"],["e4",100,"TRUE"],["e5",null,"UNKNOWN"],["e6",null,"UNKNOWN"],
 ]);
 expect(projectPrediction(model,"correlated-mean-ids")).toEqual(["e2","e4"]);
});


it("models SQL > ALL truth across empty, NULL, true, and false cases",()=>{
 const run=(candidate,values)=>runLab("sqlAll",{candidate,values});
 expect(run("10","2,5,9").result).toBe("TRUE");
 expect(run("10","2,NULL").result).toBe("UNKNOWN");
 expect(run("10","11,NULL").result).toBe("FALSE");
 expect(run("NULL","2,5").result).toBe("UNKNOWN");
 expect(run("10","").result).toBe("TRUE");
 expect(run("NULL","").result).toBe("TRUE");
 expect(projectPrediction(run("10","11,NULL"),"all-comparison-truth")).toBe("FALSE");
});


it("deduplicates UNION values across both inputs, including NULL",()=>{
 const model=runLab("sqlSetUnion",{left:"1,2,2,NULL",right:"2,3,3,NULL",mode:"UNION"});
 expect(model.result).toBe(4);
 expect(model.rows.map(row=>row.value)).toEqual([1,2,null,3]);
 expect(projectPrediction(model,"union-row-count")).toBe(4);
 const all=runLab("sqlSetUnion",{left:"1,1,NULL",right:"1,NULL",mode:"UNION ALL"});
 expect(all.result).toBe(5);
 expect(all.rows.map(row=>row.value)).toEqual([1,1,null,1,null]);
});


it("preserves duplicate rows across UNION ALL inputs",()=>{
 const model=runLab("sqlSetUnion",{left:"1,2,2",right:"2,3",mode:"UNION ALL"});
 expect(model.rows.map(row=>row.value)).toEqual([1,2,2,2,3]);
 expect(projectPrediction(model,"union-row-count")).toBe(5);
});


it("returns distinct shared rows for INTERSECT while preserving prior set modes",()=>{
 const model=runLab("sqlSetUnion",{left:"1,2,2,NULL",right:"2,3,2,NULL,NULL",mode:"INTERSECT"});
 expect(model.result).toBe(2);
 expect(model.rows.map(row=>row.value)).toEqual([2,null]);
 expect(projectPrediction(model,"union-row-count")).toBe(2);
 expect(runLab("sqlSetUnion",{left:"1,1",right:"2",mode:"UNION"}).result).toBe(2);
 expect(runLab("sqlSetUnion",{left:"1,1",right:"2",mode:"UNION ALL"}).result).toBe(3);
});


it("returns distinct left-only rows for EXCEPT, including NULL semantics",()=>{
 const model=runLab("sqlSetUnion",{left:"1,2,2,NULL,4",right:"2,3,NULL",mode:"EXCEPT"});
 expect(model.rows.map(row=>row.value)).toEqual([1,4]);
 expect(projectPrediction(model,"union-row-count")).toBe(2);
 expect(runLab("sqlSetUnion",{left:"NULL,NULL,1",right:"2",mode:"EXCEPT"}).rows.map(row=>row.value)).toEqual([null,1]);
});


it("rejects NULL and duplicate primary keys while accepting unique keys",()=>{
 const model=runLab("sqlPrimaryKey",{rows:"1:orderA,2:orderB,2:duplicate,NULL:missing,3:orderC"});
 expect(model.result).toBe(3);
 expect(model.rows.map(({key,value})=>[key,value])).toEqual([[1,"orderA"],[2,"orderB"],[3,"orderC"]]);
 expect(model.frames[2].detail).toContain("duplicate primary key");
 expect(model.frames[3].detail).toContain("cannot be NULL");
 expect(projectPrediction(model,"primary-key-accepted-count")).toBe(3);
});


it("accepts nullable foreign keys and rejects missing parent references",()=>{
 const model=runLab("sqlForeignKey",{parents:"1,2,3",children:"a:1,b:NULL,c:4,d:2"});
 expect(model.result).toBe(3);
 expect(model.rows.map(({child,parent})=>[child,parent])).toEqual([["a",1],["b","NULL"],["d",2]]);
 expect(model.frames[2].detail).toContain("parent 4 is missing");
 expect(projectPrediction(model,"foreign-key-accepted-count")).toBe(3);
});


it("enforces unique non-NULL values and exposes both NULL policies",()=>{
 const rows="a:a@x,b:b@x,c:a@x,d:NULL,e:NULL";
 const distinct=runLab("sqlUniqueConstraint",{rows,nullPolicy:"NULLS DISTINCT"});
 const notDistinct=runLab("sqlUniqueConstraint",{rows,nullPolicy:"NULLS NOT DISTINCT"});
 expect(distinct.result).toBe(4);
 expect(notDistinct.result).toBe(3);
 expect(distinct.rows.map(row=>row.row)).toEqual(["a","b","d","e"]);
 expect(notDistinct.rows.map(row=>row.row)).toEqual(["a","b","d"]);
 expect(projectPrediction(distinct,"unique-accepted-count")).toBe(4);
});


it("models CHECK UNKNOWN acceptance and separate NOT NULL rejection",()=>{
 const rows="a:-1,b:0,c:5,d:NULL";
 const check=runLab("sqlCheckConstraint",{rows,mode:"CHECK"});
 const required=runLab("sqlCheckConstraint",{rows,mode:"CHECK + NOT NULL"});
 expect(check.result).toBe(3);
 expect(check.rows.map(row=>row.row)).toEqual(["b","c","d"]);
 expect(required.result).toBe(2);
 expect(required.rows.map(row=>row.row)).toEqual(["b","c"]);
 expect(check.frames[3].detail).toContain("is UNKNOWN");
});


it("maps INSERT values by explicit columns independent of schema order",()=>{
 const first=runLab("sqlInsertExplicit",{schemaColumns:"id,name,price",columns:"name,id,price",values:"Pen,1,4"});
 const reordered=runLab("sqlInsertExplicit",{schemaColumns:"price,id,name",columns:"name,id,price",values:"Pen,1,4"});
 expect(first.rows[0]).toEqual({id:1,name:"Pen",price:4});
 expect(reordered.rows[0]).toEqual(first.rows[0]);
 expect(projectPrediction(first,"insert-row-count")).toBe(1);
 expect(()=>runLab("sqlInsertExplicit",{schemaColumns:"id,name,price",columns:"id,id",values:"1,2"})).toThrow("columns must be unique");
 expect(()=>runLab("sqlInsertExplicit",{schemaColumns:"id,name,price",columns:"name,id",values:"Pen"})).toThrow("one value for each");
});


it("updates matching rows, reports zero matches, and shows no-WHERE targeting all",()=>{
 const targeted=runLab("sqlUpdate",{rows:"1:10,2:15,3:20",whereId:"1",newPrice:"25"});
 expect(targeted.result).toBe(1);
 expect(targeted.rows.map(row=>row.price)).toEqual([25,15,20]);
 const none=runLab("sqlUpdate",{rows:"1:10,2:15",whereId:"9",newPrice:"25"});
 expect(none.result).toBe(0);
 const all=runLab("sqlUpdate",{rows:"1:10,2:15",whereId:"ALL",newPrice:"25"});
 expect(all.result).toBe(2);
 expect(all.rows.map(row=>row.price)).toEqual([25,25]);
 expect(all.frames[0].detail).toContain("No WHERE clause");
});


it("deletes targeted rows, reports zero matches, and shows no-WHERE deletion",()=>{
 const targeted=runLab("sqlDelete",{rows:"1:expired,2:active,3:cancelled",whereId:"1"});
 expect(targeted.result).toBe(1);
 expect(targeted.deleted.map(row=>row.id)).toEqual([1]);
 expect(targeted.rows.map(row=>row.id)).toEqual([2,3]);
 const none=runLab("sqlDelete",{rows:"1:expired,2:active",whereId:"9"});
 expect(none.result).toBe(0);
 const all=runLab("sqlDelete",{rows:"1:expired,2:active",whereId:"ALL"});
 expect(all.result).toBe(2);
 expect(all.rows).toEqual([]);
});


it("creates a constrained schema with zero row data",()=>{
 const model=runLab("sqlCreateTable",{tableName:"items",columns:"id:INTEGER:PRIMARY KEY,name:VARCHAR(50):NOT NULL"});
 expect(model.result).toBe(0);
 expect(model.rows).toEqual([]);
 expect(model.schema.primaryKey).toBe("id");
 expect(model.schema.columns.map(column=>column.name)).toEqual(["id","name"]);
 expect(projectPrediction(model,"created-table-row-count")).toBe(0);
 expect(()=>runLab("sqlCreateTable",{tableName:"items",columns:"id:INTEGER:NONE,id:TEXT:NONE"})).toThrow("Column names must be unique");
});


it("commits staged debit and credit together and preserves rollback option",()=>{
 const committed=runLab("sqlTransactionDecision",{accounts:"A:100,B:50",from:"A",to:"B",amount:"20",decision:"COMMIT"});
 expect(committed.result).toBe("COMMIT");
 expect(committed.rows.map(row=>row.balance)).toEqual([80,70]);
 const rolledBack=runLab("sqlTransactionDecision",{accounts:"A:100,B:50",from:"A",to:"B",amount:"20",decision:"ROLLBACK"});
 expect(rolledBack.result).toBe("ROLLBACK");
 expect(rolledBack.rows.map(row=>row.balance)).toEqual([100,50]);
 expect(projectPrediction(committed,"transaction-decision")).toBe("COMMIT");
});


it("binds the rollback lesson to restored opening balances",()=>{
 const model=runLab("sqlTransactionDecision",{accounts:"A:100,B:50",from:"A",to:"B",amount:"20",decision:"ROLLBACK"});
 expect(model.result).toBe("ROLLBACK");
 expect(model.rows.map(row=>row.balance)).toEqual([100,50]);
 expect(projectPrediction(model,"transaction-decision")).toBe("ROLLBACK");
});


it("rolls back only changes after a savepoint and keeps earlier pending work",()=>{
 const model=runLab("sqlSavepoint",{accounts:"A:100,B:50,C:20",firstFrom:"A",firstTo:"B",firstAmount:"10",optionalFrom:"B",optionalTo:"C",optionalAmount:"15"});
 expect(model.result).toBe("ROLLED BACK TO SAVEPOINT");
 expect(model.rows.map(row=>row.balance)).toEqual([90,60,20]);
 expect(model.frames[2].cells.map(cell=>cell.value)).toContain("account=B · balance=45");
 expect(model.frames.at(-1).detail).toContain("still open and uncommitted");
 expect(projectPrediction(model,"savepoint-result")).toBe("ROLLED BACK TO SAVEPOINT");
});


it("keeps debit and credit atomic when the second write fails",()=>{
 const committed=runLab("sqlTransactionDecision",{accounts:"A:100,B:50",from:"A",to:"B",amount:"20",decision:"COMMIT",failAfterDebit:"false"});
 expect(committed.result).toBe("COMMIT");
 expect(committed.rows.map(row=>row.balance)).toEqual([80,70]);
 const failed=runLab("sqlTransactionDecision",{accounts:"A:100,B:50",from:"A",to:"B",amount:"20",decision:"COMMIT",failAfterDebit:"true"});
 expect(failed.result).toBe("ROLLBACK");
 expect(failed.rows.map(row=>row.balance)).toEqual([100,50]);
 expect(failed.frames.some(frame=>frame.detail.includes("no partial transfer is committed"))).toBe(true);
});


it("models lexicographic composite-index prefixes without claiming a query plan",()=>{
 const index=(predicate)=>runLab("sqlIndexPrefix",{keys:"tenant_id,created_at",predicate});
 expect(index("leading-and-next-range").result).toBe(2);
 expect(index("leading-only").result).toBe(1);
 expect(index("second-only").result).toBe(0);
 expect(index("second-only").frames.at(-1).detail).toContain("require a DBMS");
});


it("shows index maintenance tradeoffs without inventing performance cost",()=>{
 const run=(operation,indexCount="3")=>runLab("sqlIndexMaintenance",{operation,indexCount});
 expect(run("INSERT").result).toBe(3);
 expect(run("DELETE").result).toBe(3);
 expect(run("UPDATE INDEXED COLUMN").result).toBe(1);
 expect(run("UPDATE NON-INDEXED COLUMN").result).toBe(0);
 expect(run("INSERT","0").result).toBe(0);
 expect(run("INSERT").frames.at(-1).detail).toContain("No actual query plan or runtime cost is predicted");
});


it("distinguishes planned strategy from execution without fabricating a plan",()=>{
 const plan=runLab("sqlExplainSemantics",{command:"EXPLAIN"});
 const analyze=runLab("sqlExplainSemantics",{command:"EXPLAIN ANALYZE"});
 expect(plan.result).toBe("PLANNED STRATEGY ONLY");
 expect(analyze.result).toBe("EXECUTES QUERY; REQUIRES LIVE DB");
 expect(plan.frames.at(-1).detail).toContain("Actual operators");
 expect(analyze.frames[1].detail).toContain("does not execute it");
 expect(projectPrediction(plan,"explain-mode")).toBe("PLANNED STRATEGY ONLY");
});


it("distinguishes direct timestamp range from a wrapped column expression",()=>{
 const direct=runLab("sqlSargableRange",{column:"created_at",shape:"DIRECT RANGE"});
 const wrapped=runLab("sqlSargableRange",{column:"created_at",shape:"WRAPPED FUNCTION"});
 expect(direct.result).toBe("DIRECT RANGE SHAPE");
 expect(direct.frames[1].detail).toContain("created_at >= start AND created_at < end");
 expect(wrapped.result).toBe("WRAPPED COLUMN FUNCTION");
 expect(wrapped.frames[1].detail).toContain("DATE(created_at) = day");
 expect(direct.frames.at(-1).detail).toContain("EXPLAIN output");
});


it("ranks tied amounts with gaps, excludes NULL, and returns by ID",()=>{
 const model=runLab("sqlRankPeers",{rows:"10:80,11:NULL,12:20,13:80",inspectId:"12"});
 expect(model.result).toBe(3);
 expect(model.rows.map(({id,amount,rank})=>[id,amount,rank])).toEqual([[10,80,1],[12,20,3],[13,80,1]]);
 expect(projectPrediction(model,"rank-peer-position")).toBe(3);
 expect(model.frames[0].rows.map(row=>row[3])).toEqual([1,1,3]);
});


it("uses DENSE_RANK without gaps while preserving RANK behavior",()=>{
 const dense=runLab("sqlRankPeers",{rows:"10:80,11:NULL,12:20,13:80",inspectId:"12",mode:"DENSE_RANK"});
 expect(dense.result).toBe(2);
 expect(dense.rows.map(row=>row.rank)).toEqual([1,2,1]);
 const competition=runLab("sqlRankPeers",{rows:"10:80,11:NULL,12:20,13:80",inspectId:"12",mode:"RANK"});
 expect(competition.result).toBe(3);
 expect(dense.frames[0].detail).toContain("without gaps");
});


it("assigns distinct deterministic row numbers and keeps RANK modes",()=>{
 const numbered=runLab("sqlRankPeers",{rows:"10:80,11:NULL,12:20,13:80",inspectId:"13",mode:"ROW_NUMBER"});
 expect(numbered.result).toBe(3);
 expect(numbered.rows.map(row=>[row.id,row.rank])).toEqual([[10,2],[12,1],[13,3]]);
 expect(numbered.frames[0].detail).toContain("ID tie-breaker");
 expect(runLab("sqlRankPeers",{rows:"10:80,12:20,13:80",inspectId:"12",mode:"RANK"}).result).toBe(3);
});

it("re-evaluates an ordinary view against changed base rows",()=>{
 const first=runLab("sqlActiveUsersView",{rows:"1:1,2:0,3:NULL"});
 expect(first.result).toBe(1);
 expect(first.rows).toEqual([{id:1}]);
 const changed=runLab("sqlActiveUsersView",{rows:"1:0,2:1,3:NULL"});
 expect(changed.rows).toEqual([{id:2}]);
 expect(()=>runLab("sqlActiveUsersView",{rows:"1:1,1:0"})).toThrow();
});

it("keeps object state isolated and protects balance invariants",()=>{
 const isolated=runLab("objectBalances",{a:"10",b:"20",amount:"5"});
 expect(isolated.result).toBe("15,20");
 const blocked=runLab("guardedWithdrawal",{balance:"50",amount:"70",mode:"guarded"});
 expect(blocked.result).toBe(50);
 expect(runLab("guardedWithdrawal",{balance:"50",amount:"70",mode:"direct"}).result).toBe(-20);
});
it("models public and private Java getter access from another class",()=>{
 expect(runLab("javaAccessBoundary",{visibility:"public",balance:"50"}).result).toBe("allowed");
 expect(runLab("javaAccessBoundary",{visibility:"private",balance:"50"}).result).toBe("blocked");
});

it.each([
 ["private","same package","blocked"],
 ["private","declaring class","allowed"],
 ["protected","same package","allowed"],
 ["protected","outside subclass","allowed"],
 ["protected","outside unrelated","blocked"],
 ["package","same package","allowed"],
 ["package","outside subclass","blocked"],
 ["public","outside unrelated","allowed"],
])("checks Java %s access from %s",(modifier,context,expected)=>{
 expect(runLab("javaMemberAccess",{modifier,context}).result).toBe(expected);
});

it("distinguishes a returned number, list copy and exposed list alias",()=>{
 expect(runLab("getterExposure",{mode:"value",initial:"50",change:"10"}).result).toBe(50);
 expect(runLab("getterExposure",{mode:"copy",initial:"2",change:"1"}).result).toBe(2);
 expect(runLab("getterExposure",{mode:"alias",initial:"2",change:"1"}).result).toBe(3);
});

it("updates both order fields only when cancellation is accepted",()=>{
 const inputs={time:"100",previousTime:"50"};
 expect(runLab("orderCancel",{...inputs,status:"open"}).result).toBe("cancelled,100");
 expect(runLab("orderCancel",{...inputs,status:"shipped"}).result).toBe("shipped,none");
 expect(runLab("orderCancel",{...inputs,status:"cancelled"}).result).toBe("cancelled,50");
});

it("checks Java constructor delegation and named creation policies",()=>{
 expect(runLab("pointConstruction",{form:"default",x:"7",y:"4"}).result).toBe("0,0");
 expect(runLab("pointConstruction",{form:"coordinates",x:"3",y:"-2"}).result).toBe("3,-2");
 expect(runLab("namedMoneyFactory",{rupees:"100"}).result).toBe(10000);
 expect(runLab("namedMoneyFactory",{rupees:"-1"}).result).toBe("rejected");
 expect(runLab("requestBuilder",{url:"https://example.com",timeout:"1000",header:"Accept: application/json"}).result).toBe("built");
 expect(runLab("requestBuilder",{url:"",timeout:"1000",header:""}).result).toBe("rejected");
 expect(runLab("requestBuilder",{url:"https://example.com",timeout:"0",header:""}).result).toBe("rejected");
});

it("checks Java abstraction, dispatch, and reference boundaries",()=>{
 expect(runLab("abstractShape",{"kind":"shape","radius":"3"}).result).toBe("blocked");
 expect(runLab("abstractShape",{"kind":"circle","radius":"3"}).result).toBe(9);
 expect(runLab("printableContract",{"kind":"ticket"}).result).toBe("Ticket");
 expect(runLab("printableContract",{"kind":"missing"}).result).toBe("blocked");
 expect(runLab("javaFinalRule",{"target":"class","final":"yes","action":"extend"}).result).toBe("blocked");
 expect(runLab("javaFinalRule",{"target":"class","final":"yes","action":"mutate"}).result).toBe("allowed");
 expect(runLab("javaFinalRule",{"target":"method","final":"yes","action":"override"}).result).toBe("blocked");
 expect(runLab("javaFinalRule",{"target":"method","final":"yes","action":"overload"}).result).toBe("allowed");
 expect(runLab("javaBinding",{"mode":"overload","declared":"base","actual":"derived"}).result).toBe("base");
 expect(runLab("javaBinding",{"mode":"override","declared":"base","actual":"derived"}).result).toBe("derived");
 expect(runLab("javaBinding",{"mode":"static","declared":"base","actual":"derived"}).result).toBe("base");
 expect(runLab("superValidation",{"balance":"100","amount":"70","limit":"60"}).result).toBe("rejected");
 expect(runLab("superValidation",{"balance":"100","amount":"50","limit":"60"}).result).toBe("accepted");
 expect(runLab("superValidation",{"balance":"30","amount":"50","limit":"60"}).result).toBe("rejected");
 expect(runLab("shapeReference",{"mode":"upcast","actual":"circle","target":"square"}).result).toBe("circle");
 expect(runLab("shapeReference",{"mode":"downcast","actual":"square","target":"circle"}).result).toBe("blocked");
 expect(runLab("shapeReference",{"mode":"downcast","actual":"circle","target":"circle"}).result).toBe("allowed");
 expect(runLab("covariantReturn",{"type":"circle"}).result).toBe("allowed");
 expect(runLab("covariantReturn",{"type":"unrelated"}).result).toBe("blocked");
 expect(runLab("shapeCollection",{"sides":"square:3,circle:2"}).result).toBe("9,4");
});

it("checks design principle and object collaboration boundaries",()=>{
 expect(runLab("paymentGateway",{provider:"legacy",amount:"100",available:"yes",inspect:"argument"}).result).toBe(10000);
 expect(runLab("responsibilitySplit",{"design":"split","change":"format"}).result).toBe("InvoiceFormatter");
 expect(runLab("responsibilitySplit",{"design":"combined","change":"calculation"}).result).toBe("InvoiceService");
 expect(runLab("discountPolicy",{"subtotal":"200","policy":"tenpercent"}).result).toBe(180);
 expect(runLab("discountPolicy",{"subtotal":"20","policy":"fixed"}).result).toBe(0);
 expect(runLab("accountSubstitution",{"type":"readonly","balance":"50","amount":"10"}).result).toBe("violated");
 expect(runLab("accountSubstitution",{"type":"writable","balance":"50","amount":"10"}).result).toBe("holds");
 expect(runLab("deviceContract",{"device":"printer","contract":"print-and-scan"}).result).toBe("mismatch");
 expect(runLab("deviceContract",{"device":"printer","contract":"print"}).result).toBe("fits");
 expect(runLab("paymentGateway",{"provider":"legacy","amount":"100","available":"yes"}).result).toBe("accepted");
 expect(runLab("paymentGateway",{"provider":"wallet","amount":"100","available":"no"}).result).toBe("declined");
 expect(runLab("repositoryInjection",{"repository":"fake","found":"no"}).result).toBe("missing");
 expect(runLab("shippingStrategy",{"strategy":"road","weight":"10"}).result).toBe(70);
 expect(runLab("shippingStrategy",{"strategy":"air","weight":"10"}).result).toBe(170);
 expect(runLab("observerNotify",{"count":"4","unsubscribe":"1","change":"yes"}).result).toBe(3);
 expect(runLab("observerNotify",{"count":"4","unsubscribe":"1","change":"no"}).result).toBe(0);
 expect(runLab("streamDecorator",{"count":"3","logging":"yes"}).result).toBe(3);
 expect(runLab("streamDecorator",{"count":"3","logging":"no"}).result).toBe(0);
 expect(runLab("imageProxy",{"displays":"0"}).result).toBe(0);
 expect(runLab("imageProxy",{"displays":"3"}).result).toBe(1);
 expect(runLab("deploymentFacade",{"build":"fail","test":"pass"}).result).toBe("build");
 expect(runLab("deploymentFacade",{"build":"pass","test":"fail"}).result).toBe("build,test");
 expect(runLab("deploymentFacade",{"build":"pass","test":"pass"}).result).toBe("build,test,publish");
});

it("checks relational abstraction, independence and catalog estimates",()=>{
 expect(runLab("externalProjection",{"role":"directory","person":"Anu","salary":"100"}).result).toBe("name");
 expect(runLab("externalProjection",{"role":"payroll","person":"Anu","salary":"100"}).result).toBe("name,salary");
 expect(runLab("storageAbstraction",{"layout":"heap","id":"2"}).result).toBe("Dev");
 expect(runLab("storageAbstraction",{"layout":"btree","id":"2"}).result).toBe("Dev");
 expect(runLab("logicalIndependence",{"layout":"single","id":"2"}).result).toBe("Dev,HR");
 expect(runLab("logicalIndependence",{"layout":"split","id":"2"}).result).toBe("Dev,HR");
 expect(runLab("catalogStatistics",{"rows":"1000","percent":"10"}).result).toBe(100);
 expect(runLab("conceptualEnrollment",{"students":"1,2","courses":"10,20","enrollments":"1:10,1:20,2:10,3:10,1:10"}).result).toBe(3);
});

it("checks declared key minimality, key roles and nullable references",()=>{
 expect(runLab("declaredKeys",{"rows":"1:anu@example.org:Anu,2:dev@example.org:Dev","emailKey":"0","key":"id+name"}).result).toBe("superkey");
 expect(runLab("enrollmentKey",{"rows":"1:10,1:20,2:10,1:10","key":"student+course"}).result).toBe("candidate");
 expect(runLab("enrollmentKey",{"rows":"1:10","key":"student"}).result).toBe("neither");
 expect(runLab("keyChoice",{"primary":"id","selected":"email"}).result).toBe("alternate");
 expect(runLab("keyChoice",{"primary":"email","selected":"email"}).result).toBe("primary");
 expect(runLab("identityConstraint",{"mode":"surrogate","values":"T1,T2,T1"}).result).toBe(2);
 expect(runLab("identityConstraint",{"mode":"natural","values":"978-1,978-2,978-1"}).result).toBe(2);
 expect(runLab("sqlForeignKey",{"parents":"1,2","children":"10:1,11:3"}).result).toBe(1);
 expect(runLab("sqlForeignKey",{"parents":"1,2,3","children":"1:NULL,2:1,3:9"}).result).toBe(2);
});

it("checks cardinality, attribute and normalization examples",()=>{
 expect(runLab("gradedEnrollment",{students:"1,2",courses:"10,20",enrollments:"1:10:80,1:20:92,2:10:85,1:10:95"}).rows).toEqual([{student:1,course:10,grade:80},{student:1,course:20,grade:92},{student:2,course:10,grade:85}]);
 expect(runLab("relationshipRows",{"mode":"one-to-one","parents":"1,2","relationships":"1:profileA,1:profileB,2:profileA,2:profileC"}).result).toBe(2);
 expect(runLab("relationshipRows",{"mode":"one-to-many","parents":"1,2","relationships":"1:e1,1:e2,2:e2,2:e3"}).result).toBe(3);
 expect(runLab("conceptualEnrollment",{"students":"1,2","courses":"10,20","enrollments":"1:10,1:20,2:10"}).result).toBe(3);
 expect(runLab("relationshipRows",{"mode":"required","parents":"1,2","relationships":"1:orderA,NULL:orderB,9:orderC"}).result).toBe(1);
 expect(runLab("relationshipRows",{"mode":"weak","parents":"1,2","relationships":"1:1,1:2,2:1,1:1"}).result).toBe(3);
 expect(runLab("relationshipRows",{"mode":"phones","parents":"1,2","relationships":"1:55501,1:55502,2:55501,1:55501"}).result).toBe(3);
 expect(runLab("derivedAge",{"birth":"2000-08-10","reference":"2027-01-02"}).result).toBe(26);
 expect(runLab("derivedAge",{"birth":"2000-08-10","reference":"2027-08-10"}).result).toBe(27);
 expect(runLab("addressParts",{"street":"Main Street","city":"Kurnool","postcode":"518001"}).result).toBe("Kurnool");
 expect(runLab("enrollmentAnomaly",{"design":"repeated","operation":"insert-course"}).result).toBe("blocked");
 expect(runLab("enrollmentAnomaly",{"design":"normalized","operation":"insert-course"}).result).toBe("stored");
 expect(runLab("enrollmentAnomaly",{"design":"repeated","operation":"delete-last"}).result).toBe("lost");
 expect(runLab("enrollmentAnomaly",{"design":"normalized","operation":"delete-last"}).result).toBe("retained");
 expect(runLab("departmentUpdate",{"design":"repeated","employees":"3","updated":"1"}).result).toBe("conflict");
 expect(runLab("departmentUpdate",{"design":"normalized","employees":"3","updated":"1"}).result).toBe("consistent");
});

it("checks closure, dependency covers and normalization criteria",()=>{
 expect(runLab("fdClosure",{"relation":"ABC","fds":"A->B,B->C","start":"A","target":"C","mode":"closure"}).result).toBe("ABC");
 expect(runLab("fdClosure",{"relation":"ABC","fds":"","start":"AB","target":"A","mode":"implied"}).result).toBe("implied");
 expect(runLab("fdClosure",{"relation":"ABC","fds":"A->B","start":"AC","target":"BC","mode":"implied"}).result).toBe("implied");
 expect(runLab("fdClosure",{"relation":"ABC","fds":"A->B","start":"B","target":"A","mode":"implied"}).result).toBe("not implied");
 expect(runLab("fdClosure",{"relation":"SCG","fds":"SC->G","start":"SC","target":"G","mode":"full"}).result).toBe("full");
 expect(runLab("fdClosure",{"relation":"SCG","fds":"S->G","start":"SC","target":"G","mode":"full"}).result).toBe("partial");
 expect(runLab("fdNormalForm",{"relation":"SCN","fds":"S->N","mode":"2nf"}).result).toBe("violated");
 expect(runLab("fdNormalForm",{"relation":"EDN","fds":"E->D,D->N","mode":"3nf"}).result).toBe("violated");
 expect(runLab("fdCover",{"relation":"ABC","fds":"A->BC","mode":"split"}).result).toBe("A->B,A->C");
 expect(runLab("fdCover",{"relation":"ABC","fds":"A->C,AB->C","mode":"remove-attribute","index":"2","attribute":"B"}).result).toBe("A->C,A->C");
 expect(runLab("fdCover",{"relation":"ABC","fds":"AB->C","mode":"remove-attribute","index":"1","attribute":"B"}).result).toBe("AB->C");
 expect(runLab("fdCover",{"relation":"ABC","fds":"A->B,B->C,A->C","mode":"remove-fd","index":"3"}).result).toBe("A->B,B->C");
 expect(runLab("fdDecomposition",{"relation":"ABC","fds":"A->B","left":"AB","right":"AC","mode":"lossless"}).result).toBe("lossless");
 expect(runLab("fdDecomposition",{"relation":"ABC","fds":"","left":"AB","right":"AC","mode":"lossless"}).result).toBe("lossy");
 expect(runLab("spuriousJoin",{"rows":"a:b1:c1,a:b2:c2"}).result).toBe(2);
 expect(runLab("fdDecomposition",{"relation":"ABC","fds":"A->B,B->C","left":"AB","right":"BC","mode":"preserved"}).result).toBe("preserved");
 expect(runLab("fdDecomposition",{"relation":"ABC","fds":"AB->C,C->B","left":"AC","right":"BC","mode":"preserved"}).result).toBe("not preserved");
 expect(runLab("fdNormalForm",{"relation":"ABC","fds":"AB->C,C->B","mode":"3nf"}).result).toBe("satisfied");
 expect(runLab("fdNormalForm",{"relation":"ABC","fds":"AB->C,C->B","mode":"bcnf"}).result).toBe("violated");
});

it("checks generic recovery, access paths and join algorithms",()=>{
 expect(runLab("walOrdering",{"log":"2","page":"3"}).result).toBe("holds");
 expect(runLab("walOrdering",{"log":"4","page":"3"}).result).toBe("violated");
 expect(runLab("checkpointBoundary",{"start":"4","end":"10"}).result).toBe(7);
 expect(runLab("logRecovery",{"mode":"redo","before":"10","after":"20"}).result).toBe(20);
 expect(runLab("logRecovery",{"mode":"undo","before":"10","after":"20"}).result).toBe(10);
 expect(runLab("indexAccess",{"mode":"cluster","keys":"300,100,200,150","low":"100","high":"200"}).result).toBe(3);
 expect(runLab("secondaryLookup",{"rows":"30:a@example.org,10:b@example.org,20:a@example.org","email":"a@example.org"}).result).toBe(2);
 expect(runLab("indexAccess",{"mode":"range","keys":"300,100,200,150","low":"100","high":"200"}).result).toBe(3);
 expect(runLab("indexAccess",{"mode":"hash","keys":"300,100,200,150","low":"100","high":"200"}).result).toBe(1);
 expect(runLab("joinStrategy",{"mode":"nested","parents":"1,2,3","children":"10:1,11:1,12:3,13:9"}).result).toBe(3);
 expect(runLab("joinStrategy",{"mode":"hash","parents":"1,2,3","children":"10:1,11:1,12:3,13:9"}).result).toBe(3);
});

it("checks process transitions, POSIX return semantics and scheduler boundaries",()=>{
 expect(runLab("processState",{state:"waiting",event:"wake"}).result).toBe("ready");
 expect(()=>runLab("processState",{state:"waiting",event:"dispatch"})).toThrow();
 expect(runLab("forkReturn",{pid:"42",caller:"parent"}).result).toBe(42);
 expect(runLab("forkReturn",{pid:"42",caller:"child"}).result).toBe(0);
 expect(runLab("execImage",{pid:"42",success:"no"}).result).toBe("shell child");
 expect(runLab("childLifecycle",{status:"7",event:"wait"}).result).toBe(7);
 expect(runLab("feedbackPriority",{level:"1",used:"2",quantum:"5"}).result).toBe(1);
 expect(runLab("quantumSlices",{burst:"20",quantum:"20"}).result).toBe(1);
 expect(runLab("shortestRemaining",{running:"8",arriving:"8"}).result).toBe("running");
 expect(runLab("memoryAdmission",{capacity:"100",used:"80",request:"20"}).result).toBe("admit");
});

it("checks safe allocation, wait graph and memory replacement boundaries",()=>{
 expect(runLab("safeAllocation",{available:"3",tasks:"1:4,1:5",task:"2",request:"1"}).result).toBe("reject");
 expect(runLab("safeAllocation",{available:"3",tasks:"1:4,1:5",task:"1",request:"1"}).result).toBe("grant");
 expect(runLab("waitGraph",{mode:"abort",nodes:"A,B,C,D",edges:"A:B,B:A,C:D,D:C",victim:"B"}).result).toBe("cycle");
 expect(runLab("lockOwnership",{owner:"a",actor:"a",action:"release"}).result).toBe("allowed");
 expect(runLab("addressTranslation",{pageSize:"4096",address:"4097",a:"12",b:"20",process:"b"}).result).toBe(81921);
 expect(runLab("memoryFit",{mode:"first",holes:"2,3",request:"4"}).result).toBe("none");
 expect(runLab("coalesceBlocks",{a:"4",b:"4",adjacent:"no"}).result).toBe(4);
 expect(runLab("buddySplit",{total:"16",request:"3"}).result).toBe(4);
 expect(runLab("pageVictim",{mode:"second",entries:"1:1,2:1"}).result).toBe(1);
 expect(runLab("pageResidency",{mode:"fifo",capacity:"2",sequence:"1,2,3,1,2,3"}).result).toBe(6);
});

it("checks mutex-protected state, IPC, file names and isolation boundaries",()=>{
 expect(runLab("counterUpdate",{start:"5",mode:"split"}).result).toBe(6);
 expect(runLab("counterUpdate",{start:"5",mode:"atomic"}).result).toBe(7);
 expect(runLab("protectedQueue",{mode:"split",initial:"2"}).result).toBe("inconsistent");
 expect(runLab("predicateWait",{items:"0",producer:"no",wake:"spurious"}).result).toBe("wait");
 expect(runLab("barrierArrival",{workers:"4",arrived:"4"}).result).toBe("released");
 expect(runLab("readWriteLock",{readers:"2",writer:"no",request:"read"}).result).toBe("allowed");
 expect(runLab("ipcTransfer",{mode:"stream",data:"ab|cde"}).result).toBe(5);
 expect(runLab("ipcTransfer",{mode:"messages",data:"ab|cde"}).result).toBe(2);
 expect(runLab("sharedMapping",{initial:"10",write:"20",mode:"private"}).result).toBe(10);
 expect(runLab("fileNames",{mode:"symbolic",remove:"yes"}).result).toBe("dangling");
 expect(runLab("journalReplay",{committed:"no",applied:"no"}).result).toBe("skip");
});

it("keeps VM guest kernels separate while containers share the host kernel",()=>{
 const vm=capabilityProfiles()["kinetic.os.extension.074.v3"];
 const container=capabilityProfiles()["kinetic.os.extension.075.v3"];
 expect(vm.engine).toBe("kernelSeparation");
 expect(container.engine).toBe("kernelSeparation");
 for(let workloads=1;workloads<=12;workloads++){
  const vmModel=runLab(vm.engine,{mode:"vm",count:String(workloads)});
  const containerModel=runLab(container.engine,{mode:"container",count:String(workloads)});
  expect(vmModel.result,`VM with ${workloads} guest workloads`).toBe(workloads+1);
  expect(containerModel.result,`containers with ${workloads} workloads`).toBe(1);
  expect(vmModel.frames.at(-1)?.title).toBe("Count kernels");
  expect(containerModel.frames.at(-1)?.title).toBe("Count kernels");
 }
});

it("rotates unfinished ready jobs to the tail for the existing round-robin source",()=>{
 const profile=capabilityProfiles()["kinetic.os.007.v2"];
 expect(profile.engine).toBe("quantumSlices");
 const model=runLab(profile.engine,{jobs:"A:5,B:3",quantum:"2"});
 expect(model.result).toBe("A(2), B(2), A(2), B(1), A(1)");
 expect(model.frames[1].cells).toEqual([
  {label:"Ready before",value:"A:5 → B:3"},{label:"Ran",value:"2"},
  {label:"Remaining",value:"3"},{label:"Ready after",value:"B:3 → A:3"},
 ]);
 expect(runLab(profile.engine,{burst:"5",quantum:"2"}).result).toBe(3);
 expect(()=>runLab(profile.engine,{jobs:"A:5,A:3",quantum:"2"})).toThrow(/distinct/);
 expect(()=>runLab(profile.engine,{jobs:"A:5,B:3",quantum:"0"})).toThrow(/whole number/);
});

it("schedules all known ready bursts nonpreemptively in shortest-job order",()=>{
 const profile=capabilityProfiles()["kinetic.os.006.v2"];
 expect(profile.engine).toBe("shortestRemaining");
 const model=runLab(profile.engine,{jobs:"A:6,B:2,C:4"});
 expect(model.result).toBe("B, C, A");
 expect(model.frames.slice(1).map(frame=>frame.cells.find(cell=>cell.label==="Completion")?.value)).toEqual(["2","6","12"]);
 expect(runLab(profile.engine,{jobs:"A:4,B:4,C:2"}).result).toBe("C, A, B");
 expect(runLab(profile.engine,{running:"8",arriving:"2"}).result).toBe("arriving");
 expect(()=>runLab(profile.engine,{jobs:"A:6,A:2"})).toThrow(/distinct/);
});

it("keeps Git working tree, index, HEAD and remote states distinct",()=>{
 const profile=capabilityProfiles()["kinetic.git_se.001.v2"];
 expect(profile.engine).toBe("gitSe001");
 const edit=runLab(profile.engine,{operation:"edit",base:"v1",edited:"v2"});
 expect(edit.result).toBe("unstaged change only");
 expect(edit.frames.at(-1)?.cells).toContainEqual({label:"Staged change",value:"no"});
 const stage=runLab(profile.engine,{operation:"stage",base:"v1",edited:"v2"});
 expect(stage.result).toBe("staged change, not committed");
 expect(stage.frames.at(-1)?.cells).toContainEqual({label:"HEAD",value:"v1"});
 const commit=runLab(profile.engine,{operation:"commit",base:"v1",edited:"v2"});
 expect(commit.result).toBe("clean local commit; remote unchanged");
 expect(commit.frames.at(-1)?.cells).toContainEqual({label:"HEAD",value:"v2"});
 expect(commit.frames.at(-1)?.cells).toContainEqual({label:"Remote",value:"unchanged"});
 expect(()=>runLab(profile.engine,{operation:"push",base:"v1",edited:"v2"})).toThrow(/Choose edit/);
});

it("separates OS ready waiting time from total turnaround time",()=>{
 const waitingProfile=capabilityProfiles()["kinetic.os.009.v2"],turnaroundProfile=capabilityProfiles()["kinetic.os.010.v2"];
 expect(waitingProfile.engine).toBe("schedulingMeasure");
 expect(turnaroundProfile.engine).toBe("schedulingMeasure");
 expect(runLab(waitingProfile.engine,{mode:"waiting",a:"2",b:"11",burst:"5",blocked:"0"}).result).toBe(4);
 expect(runLab(waitingProfile.engine,{mode:"waiting",a:"2",b:"15",burst:"5",blocked:"4"}).result).toBe(4);
 expect(runLab(turnaroundProfile.engine,{mode:"turnaround",a:"3",b:"15"}).result).toBe(12);
 expect(runLab("schedulingMeasure",{mode:"response",a:"2",b:"5"}).result).toBe(3);
 expect(()=>runLab(waitingProfile.engine,{mode:"waiting",a:"2",b:"5",burst:"4",blocked:"0"})).toThrow(/cannot exceed/);
});

it("preserves a process register snapshot across the existing context-switch trace",()=>{
 const profile=capabilityProfiles()["kinetic.os.003.v2"];
 expect(profile.engine).toBe("pcbResume");
 const model=runLab(profile.engine,{pc:"120",other:"300",registers:"SP:900|R1:4"});
 expect(model.result).toBe(120);
 expect(model.frames[0].detail).toContain("may disturb caches");
 expect(model.frames[0].cells).toContainEqual({label:"Saved registers",value:"SP=900, R1=4"});
 expect(model.frames.at(-1)?.cells).toContainEqual({label:"Restored registers",value:"SP=900, R1=4"});
 expect(runLab(profile.engine,{pc:"120",other:"300"}).result).toBe(120);
 expect(()=>runLab(profile.engine,{pc:"120",other:"300",registers:"R1:4|R1:8"})).toThrow(/distinct/);
});

it("maps each conceptual OSI layer to its data unit without claiming exact protocol fit",()=>{
 const profile=capabilityProfiles()["kinetic.cn.001.v2"];
 expect(profile.engine).toBe("networkLayer");
 const units={application:"data",presentation:"data",session:"data",transport:"segment",network:"packet",link:"frame",physical:"bits"};
 for(const [layer,unit] of Object.entries(units)){
  const model=runLab(profile.engine,{layer,medium:"fiber"});
  expect(model.result,layer).toBe(unit);
  expect(model.frames[0].detail).toContain("conceptual seven-layer reference");
 }
 expect(runLab(profile.engine,{layer:"physical",medium:"radio"}).frames[1].detail).toContain("radio signals");
});

it("encapsulates an HTTP request through the Internet stack without conflating ports and IPs",()=>{
 const profile=capabilityProfiles()["kinetic.cn.002.v2"];
 expect(profile.engine).toBe("networkLayer");
 const values=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
 const tcp=runLab(profile.engine,values);
 expect(tcp.result).toBe("application data → segment → IP packet → link frame");
 expect(tcp.frames[1].cells).toContainEqual({label:"Destination port",value:"443"});
 expect(tcp.frames[2].cells).toContainEqual({label:"Destination",value:"198.51.100.20"});
 expect(runLab(profile.engine,{...values,transport:"udp"}).result).toContain("datagram");
 expect(()=>runLab(profile.engine,{...values,destination:"198.51.100.256"})).toThrow(/IPv4/);
});

it("binds exact IPv4 width, subnet size and longest-prefix foundation examples",()=>{
 const width=capabilityProfiles()["kinetic.cn.006.v2"],subnet=capabilityProfiles()["kinetic.cn.007.v2"],routing=capabilityProfiles()["kinetic.cn.010.v2"];
 expect(runLab(width.engine,Object.fromEntries(width.fields.map(field=>[field.key,field.initial]))).result).toBe(32);
 expect(runLab(subnet.engine,Object.fromEntries(subnet.fields.map(field=>[field.key,field.initial]))).result).toBe(64);
 expect(runLab(routing.engine,Object.fromEntries(routing.fields.map(field=>[field.key,field.initial]))).result).toBe("specific");
 const hostBits=runLab(width.engine,{ip:"192.0.2.10",prefix:"24",mode:"bits"});
 expect(hostBits.result).toBe(8);
 expect(()=>runLab(width.engine,{ip:"192.0.2.10",prefix:"33",mode:"width"})).toThrow(/0 to 32/);
});

it("resolves a local ARP MAC while keeping a remote IP destination separate",()=>{
 const profile=capabilityProfiles()["kinetic.cn.005.v2"],values=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
 expect(profile.engine).toBe("localNextHop");
 const remote=runLab(profile.engine,values);
 expect(remote.result).toBe("02:00:00:00:00:01");
 expect(remote.frames[1].cells).toContainEqual({label:"ARP target IP",value:"192.168.1.1"});
 expect(remote.frames[3].cells).toContainEqual({label:"IP destination",value:"203.0.113.9"});
 const local=runLab(profile.engine,{...values,destination:"192.168.1.30"});
 expect(local.result).toBe("02:00:00:00:00:30");
 expect(local.frames[1].cells).toContainEqual({label:"ARP target IP",value:"192.168.1.30"});
 expect(()=>runLab(profile.engine,{...values,gatewayMac:"bad"})).toThrow(/six-octet/);
});

it("expands and canonicalizes IPv6 zero groups while preserving the 128-bit width",()=>{
 const profile=capabilityProfiles()["kinetic.cn.009.v2"],values=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
 const model=runLab(profile.engine,values);
 expect(model.result).toBe(128);
 expect(model.frames[1].cells).toContainEqual({label:"Normalized",value:"2001:db8::1"});
 expect(runLab(profile.engine,{mode:"ipv6",address:"2001:db8:0:0:1:0:0:1"}).frames[1].cells).toContainEqual({label:"Normalized",value:"2001:db8::1:0:0:1"});
 expect(()=>runLab(profile.engine,{mode:"ipv6",address:"2001:::1"})).toThrow(/valid IPv6/);
 expect(()=>runLab(profile.engine,{mode:"ipv6",address:"2001:db8::1:2:3:4:5:6:7"})).toThrow(/eight 16-bit/);
});

it("forwards a known unicast only to its recorded switch port",()=>{
 const profile=capabilityProfiles()["kinetic.cn.011.v2"],values=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
 expect(profile.engine).toBe("switchForward");
 const model=runLab(profile.engine,values);
 expect(model.result).toBe(3);
 expect(model.frames[0].cells).toContainEqual({label:"Destination MAC",value:"B"});
 expect(model.frames[1].cells).toContainEqual({label:"Egress port",value:"3"});
 const flood=runLab(profile.engine,{...values,mode:"flood"});
 expect(flood.frames[1].cells).toContainEqual({label:"Ports",value:"2,3,4"});
 expect(()=>runLab(profile.engine,{...values,target:"1"})).toThrow(/known destination MAC/);
});

it("checks network delivery, TCP and IPv4 forwarding boundaries",()=>{
 expect(runLab("byteAck",{start:"100",length:"50",gap:"yes"}).result).toBe(100);
 expect(runLab("retransmit",{delivered:"yes",acked:"yes"}).result).toBe(1);
 expect(runLab("halfClose",{side:"client",origin:"client"}).result).toBe("blocked");
 expect(runLab("subnetMath",{ip:"255.255.255.255",prefix:"0",mode:"size"}).result).toBe(4294967296);
 expect(runLab("subnetMath",{ip:"192.168.1.0",prefix:"31",mode:"broadcast"}).result).toBe("not conventional");
 expect(runLab("addressClass",{ip:"172.32.1.1"}).result).toBe("other");
 expect(runLab("routeLookup",{ip:"203.0.113.5",routes:"192.168.0.0/16:wide"}).result).toBe("no route");
 expect(runLab("localNextHop",{local:"192.168.1.20",destination:"192.168.1.30",prefix:"24",gateway:"192.168.1.1"}).result).toBe("192.168.1.30");
});

it("checks DNS, DHCP, HTTP and bounded TLS semantics",()=>{
 expect(runLab("reverseDns",{ip:"192.0.2.1"}).result).toBe("1.2.0.192.in-addr.arpa");
 expect(runLab("dhcpStage",{completed:"3"}).result).toBe("ACK");
 expect(runLab("httpMethod",{operation:"patch"}).result).toBe("PATCH");
 expect(runLab("httpStatus",{scenario:"missing-auth"}).result).toBe(401);
 expect(runLab("httpStatus",{scenario:"forbidden"}).result).toBe(403);
 expect(runLab("tlsIdentity",{requested:"example.com",certificate:"example.com",trusted:"yes"}).result).toBe("accepted");
 expect(runLab("tlsIdentity",{requested:"example.com",certificate:"other.example.com",trusted:"yes"}).result).toBe("rejected");
 expect(runLab("tlsTrafficKeys",{sender:"K1",receiver:"K2"}).result).toBe("mismatch");
 expect(runLab("authenticatedRecord",{changed:"no",key:"matching"}).result).toBe("accepted");
 expect(runLab("authenticatedRecord",{changed:"yes",key:"matching"}).result).toBe("rejected");
 expect(runLab("forwardSecrecy",{exchange:"ephemeral",compromise:"session"}).result).toBe("at risk");
});

it("checks interview contracts, invariants, overflow and regression examples",()=>{
 expect(runLab("pairContract",{values:"2",target:"4",mode:"indices"}).result).toBe("none");
 expect(runLab("pairBaseline",{values:"2,7,2,7",target:"9"}).result).toBe("matches");
 expect(runLab("shippingFeasibility",{weights:"2,3,4,2",days:"2",capacity:"5"}).result).toBe("no");
 expect(runLab("shippingFeasibility",{weights:"2,3,4,2",days:"2",capacity:"6"}).result).toBe("yes");
 expect(runLab("interviewPrefixInvariant",{values:"1,4,2,5",threshold:"3"}).result).toBe(2);
 expect(runLab("safeSquare",{m:"46340",x:"2147483647"}).result).toBe("true");
 expect(runLab("safeSquare",{m:"50000",x:"2147483647"}).result).toBe("false");
 expect(runLab("maxEarliest",{values:"-3",mode:"value"}).result).toBe(-3);
 expect(runLab("maxEarliest",{values:"8,3,8",mode:"index"}).result).toBe(0);
 expect(runLab("dynamicAppend",{n:"8",capacity:"1"}).result).toBe(15);
 expect(runLab("shrinkTie",{values:"2,8,3,8,1"}).result).toBe("8,8");
 expect(runLab("regressionLengths",{mode:"buggy",lengths:"0,1,2,5"}).result).toBe(3);
});

it("distinguishes professional evidence from unsupported assertions",()=>{
 expect(runLab("interviewCase023",{action:"evidence"}).result).toBe("supported evidence");
 expect(runLab("interviewCase023",{action:"invent"}).result).toBe("unsupported metric");
 expect(runLab("interviewCase026",{action:"contract"}).result).toBe("dependency explicit");
 expect(runLab("interviewCase026",{action:"assume"}).result).toBe("dependency ambiguous");
 expect(runLab("interviewCase053",{action:"safe"}).result).toBe("data minimized");
 expect(runLab("interviewCase055",{action:"vague"}).result).toBe("handover incomplete");
});

it("checks Git state boundaries, test design and controlled release models",()=>{
 for(const [id,state,result] of [[13,"old,edited,edited","clean"],[14,"old,old,edited","clean"],[19,"include-untracked",2],[24,"off,selected","hidden"],[25,"diverged","not possible"],[26,"conflict",0],[29,"18","eligible"],[30,"8","valid length"],[32,"skip","missing"],[34,"id","fails"],[36,"success","80,60"],[42,"19",1],[43,"changed",1],[44,"10,1,12","fails"],[48,"sha-X,sha-X","matches"],[55,"10",0]] as const){
  expect(runLab("gitSe"+String(id).padStart(3,"0"),{state}).result).toBe(result);
 }
 for(let bad=1;bad<=15;bad++)expect(runLab("gitSe018",{state:String(bad)}).result).toBe(bad);
});

it("checks SQL scalar projection, three-valued predicates, ordering and aggregates",()=>{
 for(const [id,state,result] of [[15,"NULL,3","NULL"],[17,"NULL,NULL","NULL"],[18,"NULL,1,2","UNKNOWN"],[19,"3,NULL,3","TRUE"],[20,"a.b,a.b","TRUE"],[20,"aXb,a.b","FALSE"],[20,"abc,a%","TRUE"],[20,"a,a_","FALSE"],[33,"1;4,4,3",2],[34,"",0],[35,"NULL",0],[37,"NULL","NULL"],[38,"1,2",1.5],[41,"NULL",0],[42,"1;A:NULL",1],[43,"0;A:NULL",0]] as const){
  expect(runLab("sqlProjection"+String(id).padStart(3,"0"),{state}).result).toBe(result);
 }
});

it("keeps every currently mapped Chat 3 extension bound to a capability",()=>{
 const profiles=capabilityProfiles();
 const ranges=[["sql",14,90],["oop",11,50],["dbms",14,75],["os",14,75],["cn",14,65],["git_se",13,55],["interview",20,70]] as const;
 for(const [domain,start,end] of ranges)for(let i=start;i<=end;i++){
  const id="kinetic."+domain+".extension."+String(i).padStart(3,"0")+".v3";
  expect(profiles[id],id).toBeDefined();
 }
});
it("matches bounded LIKE wildcard inputs without exponential backtracking",()=>{
 expect(runLab("sqlProjection020",{state:",%"}).result).toBe("TRUE");
 expect(runLab("sqlProjection020",{state:",_"}).result).toBe("FALSE");
 expect(runLab("sqlProjection020",{state:"😀,_"}).result).toBe("TRUE");
 expect(runLab("sqlProjection020",{state:"a".repeat(49)+"b,"+"%a".repeat(24)+"z"}).result).toBe("FALSE");
 expect(()=>runLab("gitSe024",{state:"off,invalid"})).toThrow();
});

it("replays real PostgreSQL transaction observations and rejects unrecorded schedules",()=>{
 for(const [engine,mode,result] of [
  ["pgNonrepeatableRead","read committed",20],["pgNonrepeatableRead","repeatable read",10],
  ["pgPhantomRead","read committed",2],["pgPhantomRead","repeatable read",1],
  ["pgLostUpdate","stale write",6],["pgLostUpdate","atomic increment",7],
  ["pgWriteSkew","repeatable read",0],["pgWriteSkew","serializable",1],
  ["pgReadCommitted","read committed","10,20"],["pgReadCommitted","read uncommitted","10,20"],["pgReadCommitted","repeatable read","10,10"],
  ["pgSerializable","read committed",2],["pgSerializable","serializable",1],
  ["pgSharedLock","share","allowed"],["pgSharedLock","update","blocked"],
  ["pgExclusiveLock","share","blocked"],["pgExclusiveLock","update","blocked"],["pgExclusiveLock","plain select","allowed"],
 ] as const){
  const replay=runLab(engine,{mode});
  expect(replay.result).toBe(result);
  expect(replay.observedReplay).toMatchObject({database:"PostgreSQL"});
  expect(replay.frames.at(-1).rows.length).toBe(replay.frames.length);
 }
 expect(runLab("pgSerializable",{mode:"serializable"}).frames.some(frame=>frame.cells.some(cell=>cell.value==="SQLSTATE 40001"))).toBe(true);
 expect(runLab("pgExclusiveLock",{mode:"share"}).frames.some(frame=>frame.cells.some(cell=>cell.value==="SQLSTATE 55P03"))).toBe(true);
 expect(()=>runLab("pgSharedLock",{mode:"unrecorded"})).toThrow("Choose one observed schedule");
});
