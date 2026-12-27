import type {Control,Demo,Frame} from "./contracts";
type Values=Record<string,number>;
type Cell=[string,string|number|null];
type Stage=[string,string,Cell[]];
const c=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const toggle=(key:string,label:string,initial=0)=>c(key,label,0,1,initial);
const show=(v:Cell[1])=>v===null?"NULL":String(v);
const seq=(v:(string|number)[])=>v.length?v.join(","):"empty";
function lab(id:string,title:string,rule:string,trap:string,controls:Control[],simulate:(v:Values)=>[Stage[],string|number]):Demo{
 return {id:"sql-relational-"+id,title,purpose:rule,shortcut:rule,trap,controls,trace:v=>{
 const [stages,result]=simulate(v);
 const frames:Frame[]=stages.map(([title,narration,cells])=>({title,narration,cells:cells.map(([label,value])=>({label,value:show(value)}))}));
 return [...frames,{title:"Result",narration:rule,cells:[{label:"Answer",value:String(result),active:true}],output:String(result)}];
 }};
}
type Projection="alias"|"arithmetic"|"case"|"coalesce";
function projectionLab(op:Projection):Demo{
 const rule=op==="alias"?"An output alias labels a projected expression without renaming its stored source column.":op==="arithmetic"?"Arithmetic projections compute a value per row; ordinary arithmetic with NULL yields NULL.":op==="case"?"CASE selects the first true WHEN branch; otherwise it uses ELSE.":"COALESCE returns the first non-NULL argument, including a numeric zero.";
 const controls=op==="alias"?[c("score","Stored score",0,20,7),toggle("alias","Use alias doubled_score (1=yes)",1)]:op==="arithmetic"?[c("score","Stored score",0,20,7),c("factor","Multiplier",0,5,2),toggle("missing","Stored score is NULL (1=yes)")]:op==="case"?[c("score","Score",0,100,75),c("high","First threshold",50,100,80),c("low","Second threshold",0,49,40)]:[c("first","First numeric argument",0,20,0),c("fallback","Fallback value",0,20,9),toggle("missing","First argument NULL (1=yes)")];
 return lab("project-"+op,"Trace SQL "+op,rule,"The projected result is distinct from changes to the stored source table.",controls,v=>{
 if(op==="alias"){const name=v.alias?"doubled_score":"expression";return [[["Stored row","The source column is named score.",[["score",v.score]]],["Project score*2","Give the result an optional alias.",[[name,2*v.score],["Source column","score"]]]],name+":"+2*v.score]}
 if(op==="arithmetic"){const raw=v.missing?null:v.score,result=raw===null?null:raw*v.factor;return [[["Source row","Read the possibly NULL score.",[["score",raw],["factor",v.factor]]],["Multiply","NULL propagates through this expression.",[["Projected value",result]]]],show(result)]}
 if(op==="case"){const result=v.score>=v.high?"high":v.score>=v.low?"medium":"low";return [[["Input","CASE tests branches in order.",[["Score",v.score]]],["First test","Check the first threshold.",[["score≥"+v.high,v.score>=v.high?"TRUE":"FALSE"]]],["Select result",v.score>=v.high?"Stop at first matching branch.":"Continue to next WHEN or ELSE.",[["Label",result]]]],result]}
 const first=v.missing?null:v.first,result=first===null?v.fallback:first;return [[["Arguments","Scan COALESCE arguments from left to right.",[["First",first],["Fallback",v.fallback]]],["Choose","Zero is a value, not absence.",[["Chosen",result]]]],result];
 });
}
type Predicate="between"|"in"|"like"|"is-null";
function predicateLab(op:Predicate):Demo{
 const rule=op==="between"?"BETWEEN includes both endpoints.":op==="in"?"IN returns TRUE for a matching non-NULL list member; unresolved NULL comparisons can yield UNKNOWN.":op==="like"?"In SQL LIKE, % matches zero or more characters and _ matches exactly one.":"IS NULL detects an absent value; equality to NULL does not.";
 const controls=op==="between"?[c("low","Lower endpoint",0,10,3),c("width","Range width",0,10,4),c("value","Candidate score",0,20,7)]:op==="in"?[c("value","Candidate",0,5,3),c("member","Second list member",0,5,4),toggle("missing","Second list member NULL (1=yes)")]:op==="like"?[c("word","Candidate (0=ab, 1=acb, 2=accb, 3=a, 4=axb)",0,4,2),toggle("single","Use a_b instead of a%b (1=yes)")]:[c("value","Score",0,10,0),toggle("missing","Score is NULL (1=yes)")];
 return lab("predicate-"+op,"SQL "+op+" predicate",rule,"WHERE retains only TRUE; FALSE and UNKNOWN are both excluded.",controls,v=>{
 let verdict:string,input:Cell[];
 if(op==="between"){input=[["Lower",v.low],["Upper",v.low+v.width],["Candidate",v.value]];verdict=v.value>=v.low&&v.value<=v.low+v.width?"TRUE":"FALSE"}
 else if(op==="in"){input=[["Candidate",v.value],["List member 1",1],["List member 2",v.missing?null:v.member]];verdict=v.value===1||!v.missing&&v.value===v.member?"TRUE":v.missing?"UNKNOWN":"FALSE"}
 else if(op==="like"){const word=["ab","acb","accb","a","axb"][v.word];input=[["String",word],["Pattern",v.single?"a_b":"a%b"]];verdict=(v.single?/^a.b$/:/^a.*b$/).test(word)?"TRUE":"FALSE"}
 else{input=[["Score",v.missing?null:v.value]];verdict=v.missing?"TRUE":"FALSE"}
 return [[["Read predicate inputs","Inspect values before evaluation.",input],["Evaluate",rule,[["Truth value",verdict],["WHERE",verdict==="TRUE"?"keep":"discard"]]]],verdict];
 });
}
type Ordering="desc"|"ties"|"null-last"|"alias"|"limit"|"offset"|"keyset"|"with-ties";
function orderLab(op:Ordering):Demo{
 const rules:Record<Ordering,string>={desc:"Descending ordering places larger non-NULL scores first.",ties:"A secondary sort key resolves ties in the first key.", "null-last":"Explicit NULLS LAST places missing sort values after non-NULL values.",alias:"ORDER BY can reference a projected alias.","limit":"A row cap keeps a prefix of the chosen deterministic order.",offset:"OFFSET skips a prefix of the chosen deterministic order.",keyset:"A unique ordering key allows resuming after the last seen key.","with-ties":"WITH TIES also returns rows tied on the ordering key of the last included row."};
 const controls=[...(op==="keyset"?[]:[c("second","Row B score",0,9,5),c("third","Row C score",0,9,5)]),...(op==="ties"?[toggle("reverse","Secondary ID order descending (1=yes)")]:[]),...(op==="null-last"?[toggle("missing","Row C is NULL (1=yes)",1)]:[]),...(op==="limit"||op==="with-ties"?[c("count","Requested row count",1,4,2)]:op==="offset"?[c("count","Rows to skip",0,4,2)]:op==="keyset"?[c("cursor","Last seen unique ID",0,4,2)]:[])];
 return lab("order-"+op,"SQL "+op.replace(/-/g," ")+" operation",rules[op],"Without ORDER BY, SQL does not guarantee result order; ties need a full ordering key where deterministic row choice matters.",controls,v=>{
 const rows=[{id:1,score:8},{id:2,score:v.second??5},{id:3,score:op==="null-last"&&v.missing?null:v.third??5},{id:4,score:1}];
 let sorted=[...rows].sort((a,b)=>a.score===null?b.score===null?a.id-b.id:1:b.score===null?-1:b.score-a.score||(op==="ties"&&v.reverse?b.id-a.id:a.id-b.id));
 if(op==="keyset")sorted=[...rows].sort((a,b)=>a.id-b.id);
 const stages:Stage[]=[["Input relation","Four rows with stable ID values.",rows.map(r=>["ID "+r.id,r.score])],["Order",op==="keyset"?"Order by unique ID ascending.":op==="alias"?"Project doubled score; order by doubled_score descending.":op==="ties"?"Order by score descending, then ID "+(v.reverse?"descending.":"ascending."):"Order by score descending; use ID ascending as illustrative tie-breaker except WITH TIES.",sorted.map(r=>["ID "+r.id,op==="alias"?2*(r.score??0):r.score])]];
 let out=sorted;
 if(op==="limit")out=sorted.slice(0,v.count);
 if(op==="offset")out=sorted.slice(v.count);
 if(op==="keyset")out=sorted.filter(r=>r.id>v.cursor).slice(0,2);
 if(op==="with-ties"){const boundary=sorted[v.count-1].score;out=sorted.filter((r,i)=>i<v.count||r.score===boundary)}
 stages.push(["Selected rows",rules[op],out.map(r=>["ID "+r.id,r.score])]);
 return [stages,seq(out.map(r=>r.id))];
 });
}
type GroupOp="count"|"sum"|"mean"|"prefilter";
function groupLab(op:GroupOp):Demo{
 const rule=op==="count"?"HAVING COUNT(*) filters completed groups by row count.":op==="sum"?"HAVING SUM(score) filters completed groups by total.":op==="mean"?"HAVING AVG(score) filters by group mean, not by individual rows.":"WHERE removes rows before group totals are computed.";
 const controls=[c("a","Second A score",0,10,4),c("b","Second B score",0,10,8),c("threshold",op==="count"?"Strict count cutoff":op==="sum"?"Strict total cutoff":"Strict score/mean cutoff",0,op==="count"?3:op==="sum"?20:10,op==="count"?1:op==="sum"?10:5)];
 return lab("group-"+op,"Group "+op+" and filter",rule,"A WHERE predicate changes the rows entering aggregation; HAVING changes which aggregate groups survive.",controls,({a,b,threshold})=>{
 const input=[{g:"A",v:2},{g:"A",v:a},{g:"B",v:b},{g:"C",v:7}];
 const active=op==="prefilter"?input.filter(r=>r.v>threshold):input;
 const groups=["A","B","C"].map(g=>({g,rows:active.filter(r=>r.g===g).map(r=>r.v)})).filter(g=>g.rows.length);
 const stats=groups.map(g=>({g:g.g,value:op==="count"?g.rows.length:op==="mean"?g.rows.reduce((s,x)=>s+x,0)/g.rows.length:g.rows.reduce((s,x)=>s+x,0)}));
 const result=op==="prefilter"?stats:stats.filter(g=>g.value>threshold);
 return [[["Input rows","Rows contain a group and score.",input.map((r,i)=>["Row "+i,r.g+":"+r.v])],["Group input",op==="prefilter"?"Apply WHERE before grouping.":"All input rows enter aggregation.",active.map((r,i)=>["Row "+i,r.g+":"+r.v])],["Aggregate","Compute the chosen value for each nonempty group.",stats.map(g=>[g.g,g.value])],["Output",rule,result.map(g=>[g.g,g.value])]],seq(result.map(g=>g.g+":"+g.value))];
 });
}
type Join="composite"|"range"|"cartesian"|"self"|"cross"|"full"|"right";
function joinLab(op:Join):Demo{
 const rule=op==="composite"?"Join on every component of a composite relationship key.":op==="range"?"A non-equality join can match a value against a range.":op==="cartesian"?"A relationship predicate prevents unrelated Cartesian combinations.":op==="self"?"Aliases let the same table play employee and manager roles.":op==="cross"?"A CROSS JOIN emits every pair of rows.":op==="full"?"A full outer join preserves unmatched rows on both sides.":"A right outer join preserves every right row.";
 const controls=op==="composite"?[toggle("full","Match both key columns (1=yes)",1)]:op==="range"?[c("score","Score",0,20,10),c("boundary","First band's inclusive maximum",0,19,9)]:op==="cartesian"?[toggle("matched","Use relationship predicate (1=yes)",1)]:op==="self"?[c("manager","Employee 3 manager ID (0=none)",0,2,1)]:op==="cross"?[c("a","Left row count",1,4,2),c("b","Right row count",1,4,3)]:[c("right","Second right key",1,4,3)];
 return lab("join-"+op,op+" join trace",rule,"One output row corresponds to a matched pair, or an outer-join NULL extension.",controls,v=>{
 let input:Cell[]=[],out:string[]=[];
 if(op==="composite"){const left=[{a:1,b:1},{a:1,b:2}],right=[{a:1,b:1,name:"X"},{a:1,b:2,name:"Y"}];input=[["Left","(1,1),(1,2)"],["Right","(1,1):X,(1,2):Y"]];out=left.flatMap(l=>right.filter(r=>l.a===r.a&&(!v.full||l.b===r.b)).map(r=>l.b+":"+r.name))}
 else if(op==="range"){input=[["Score",v.score],["Band A","0–"+v.boundary],["Band B",(v.boundary+1)+"–20"]];out=[v.score<=v.boundary?"A":"B"]}
 else if(op==="cartesian"){input=[["Left keys","1,2"],["Right keys","1,3"]];out=[1,2].flatMap(l=>[1,3].filter(r=>!v.matched||l===r).map(r=>l+":"+r))}
 else if(op==="self"){input=[["Employee 1","manager NULL"],["Employee 2","manager 1"],["Employee 3","manager "+(v.manager||"NULL")]];out=["2:1",...(v.manager?["3:"+v.manager]:[])]}
 else if(op==="cross"){input=[["Left rows",v.a],["Right rows",v.b]];out=Array.from({length:v.a},(_,i)=>Array.from({length:v.b},(_,j)=>(i+1)+":"+(j+1))).flat()}
 else {const left=[1,2],right=[1,v.right];input=[["Left keys",left.join(",")],["Right keys",right.join(",")]];for(const l of left){const matches=right.map((r,j)=>({r,j})).filter(r=>r.r===l);for(const m of matches)out.push(l+":R"+(m.j+1));if(op==="full"&&!matches.length)out.push(l+":NULL")}right.forEach((r,j)=>{if(!left.includes(r))out.push("NULL:R"+(j+1))})}
 return [[["Relations","Inspect the two roles before matching.",input],["Join result",rule,out.map((x,i)=>["Row "+(i+1),x])]],seq(out)];
 });
}
type Subquery="scalar"|"membership"|"exists"|"not-exists"|"all";
function subLab(op:Subquery):Demo{
 const rule=op==="scalar"?"A scalar subquery must return at most one row; no rows yields NULL.":op==="membership"?"IN tests membership in a one-column result with SQL NULL semantics.":op==="exists"?"EXISTS tests whether any row is returned, regardless of projected values.":op==="not-exists"?"NOT EXISTS tests the absence of a matching correlated row.":"x > ALL requires x to exceed every value in this nonempty non-NULL result.";
 const controls=op==="scalar"?[c("size","Subquery row count",0,2,1),c("value","First projected value",0,9,5)]:op==="membership"?[c("value","Outer value",0,9,4),c("other","Subquery second value",0,9,5),toggle("missing","Second row NULL (1=yes)")]:op==="exists"?[c("size","Rows returned",0,3,1),toggle("missing","Projected value NULL (1=yes)",1)]:op==="not-exists"?[c("customer","Outer customer ID",1,3,2),c("order","Order customer ID",1,3,1)]:[c("value","Outer value",0,15,8),c("first","Subquery first value",0,10,3),c("second","Subquery second value",0,10,7)];
 return lab("subquery-"+op,"SQL "+op+" subquery",rule,"Do not confuse row existence with the contents of a projected scalar.",controls,v=>{
 let result:string,input:Cell[];
 if(op==="scalar"){input=[["Returned row count",v.size],["First value",v.size?v.value:"none"]];result=v.size===0?"NULL":v.size===1?String(v.value):"cardinality error"}
 else if(op==="membership"){input=[["Outer value",v.value],["Subquery values","2,"+(v.missing?"NULL":v.other)]];result=v.value===2||!v.missing&&v.value===v.other?"TRUE":v.missing?"UNKNOWN":"FALSE"}
 else if(op==="exists"){input=[["Rows",v.size],["Projected value",v.missing?null:1]];result=v.size?"TRUE":"FALSE"}
 else if(op==="not-exists"){input=[["Outer customer",v.customer],["Order customer",v.order]];result=v.customer===v.order?"FALSE":"TRUE"}
 else{input=[["Outer value",v.value],["First",v.first],["Second",v.second]];result=v.value>v.first&&v.value>v.second?"TRUE":"FALSE"}
 return [[["Execute inner query","Determine the inner result for this scenario.",input],["Evaluate outer expression",rule,[["Result",result]]]],result];
 });
}
const byNumber:Record<number,Demo>={14:projectionLab("alias"),15:projectionLab("arithmetic"),16:projectionLab("case"),17:projectionLab("coalesce"),18:predicateLab("between"),19:predicateLab("in"),20:predicateLab("like"),21:predicateLab("is-null"),26:orderLab("desc"),27:orderLab("ties"),28:orderLab("null-last"),29:orderLab("alias"),30:orderLab("limit"),31:orderLab("offset"),32:orderLab("keyset"),33:orderLab("with-ties"),42:groupLab("count"),43:groupLab("sum"),44:groupLab("mean"),45:groupLab("prefilter"),46:joinLab("composite"),48:joinLab("range"),49:joinLab("cartesian"),54:joinLab("self"),55:joinLab("cross"),56:joinLab("full"),57:joinLab("right"),58:subLab("scalar"),59:subLab("membership"),62:subLab("exists"),63:subLab("not-exists"),65:subLab("all")};
export const sqlRelationalLabs=Object.values(byNumber);
export const sqlRelationalBindings:Readonly<Record<string,string>>=Object.fromEntries(Object.entries(byNumber).map(([n,d])=>["kinetic.sql.extension."+n.padStart(3,"0")+".v3",d.id]));
