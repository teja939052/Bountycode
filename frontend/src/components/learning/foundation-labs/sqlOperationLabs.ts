import type {Control,Demo,Frame} from "./contracts";

const cell=(label:string,value:unknown,active=false)=>({label,value:value===null?"NULL":String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const sequence=(values:(number|string)[])=>values.length?values.join(","):"empty";

type Aggregate="count-all"|"count-value"|"count-distinct"|"sum"|"average"|"minimum"|"maximum"|"empty-fallback";
const aggregateNames:Record<Aggregate,string>={
 "count-all":"COUNT(*)","count-value":"COUNT(score)","count-distinct":"COUNT(DISTINCT score)",
 sum:"SUM(score)",average:"AVG(score)",minimum:"MIN(score)",maximum:"MAX(score)","empty-fallback":"COALESCE(SUM(score),0)"
};
const aggregateRules:Record<Aggregate,[string,string]>={
 "count-all":["Every input row contributes one, including rows with NULL scores.","COUNT(score) is not the same as COUNT(*)."],
 "count-value":["Only non-NULL expressions count; duplicates still count.","Do not count NULL values or discard duplicate non-NULL values."],
 "count-distinct":["Only distinct non-NULL scores count.","NULL does not become a distinct counted score."],
 sum:["Add non-NULL scores; no non-NULL input yields NULL.","An absent sum is not automatically zero."],
 average:["Divide the non-NULL sum by the non-NULL count; no values yields NULL.","Do not divide by the number of rows including NULL."],
 minimum:["Select the smallest non-NULL score; no values yields NULL.","NULL is not a numeric zero."],
 maximum:["Select the largest non-NULL score; no values yields NULL.","MAX(score) alone does not select the other columns of the highest-scoring row."],
 "empty-fallback":["Compute SUM first, then replace a NULL result with zero.","A NULL result and a real numeric zero have different origins."]
};
export function aggregateResult(kind:Aggregate,rows:(number|null)[]):number|null {
 const observed=rows.filter((v):v is number=>v!==null);
 const sum=observed.reduce((s,v)=>s+v,0);
 switch(kind){
 case "count-all":return rows.length;
 case "count-value":return observed.length;
 case "count-distinct":return new Set(observed).size;
 case "sum":return observed.length?sum:null;
 case "average":return observed.length?sum/observed.length:null;
 case "minimum":return observed.length?Math.min(...observed):null;
 case "maximum":return observed.length?Math.max(...observed):null;
 case "empty-fallback":return sum;
 }
}
function aggregateLab(kind:Aggregate):Demo{
 const [rule,trap]=aggregateRules[kind],expr=aggregateNames[kind];
 return {id:"sql-aggregate-"+kind,title:expr+" across rows",purpose:rule,
 controls:[control("first","First score",0,9,4),control("second","Second score",0,9,4),control("missing","First score missing (1=yes)",0,1,0),control("size","Number of input rows",0,3,3)],
 trace:({first,second,missing,size})=>{
  const rows:(number|null)[]=[missing?null:first,second,null];const input=rows.slice(0,size);
  const f:Frame[]=[frame("Input relation","The query sees only these input rows.",input.map((v,i)=>cell("Row "+(i+1),v)))];
  input.forEach((v,i)=>{const prior=input.slice(0,i+1);f.push(frame("Process row "+(i+1),rule,[...input.map((x,j)=>cell("Row "+(j+1),x,j===i)),cell("Current result",aggregateResult(kind,prior),true)]))});
  const raw=aggregateResult(kind,input),result=raw===null?"NULL":String(Number(raw.toFixed(4)));
  return [...f,frame("Query result",rule+" Numeric averages are rounded to four decimal places for display.",[cell(expr,result,true)],result)];
 },shortcut:rule,trap};
}

type SetOp="union"|"union-all"|"intersect"|"except";
const setRules:Record<SetOp,[string,string]>={
 union:["UNION removes duplicate result rows.","UNION does not preserve duplicate rows."],
 "union-all":["UNION ALL preserves every occurrence.","UNION ALL does not deduplicate."],
 intersect:["INTERSECT returns distinct rows present in both inputs.","A row found only in one input is not an intersection."],
 except:["EXCEPT returns distinct left rows absent from the right.","EXCEPT is directional; swapping inputs can change the answer."]
};
export function setResult(op:SetOp,a:number[],b:number[]):number[]{
 const values=op==="union"?[...new Set([...a,...b])]:op==="union-all"?[...a,...b]:op==="intersect"?[...new Set(a.filter(v=>b.includes(v)))]:[...new Set(a.filter(v=>!b.includes(v)))];
 return values.sort((x,y)=>x-y);
}
function setLab(op:SetOp):Demo{
 const [rule,trap]=setRules[op];
 return {id:"sql-set-"+op,title:op.toUpperCase().replace("-"," ")+" result rows",purpose:rule,
 controls:[control("left","Third left value",1,5,2),control("right","Second right value",1,5,3),control("size","Right row count",0,2,2)],
 trace:({left,right,size})=>{
 const a=[1,2,left],b=[2,right].slice(0,size),out=setResult(op,a,b);
 const cells=[...a.map((v,i)=>cell("A"+(i+1),v)),...b.map((v,i)=>cell("B"+(i+1),v))];
 return [frame("Two query results","Both queries return one numeric column with compatible types.",cells),
 frame("Apply operation",rule,[...cells,cell("Operation",op.toUpperCase(),true)]),
 frame("Result",rule+" Sorted here for comparison; real SQL requires ORDER BY for guaranteed order.",out.map((v,i)=>cell("Row "+(i+1),v)),sequence(out))];
 },shortcut:rule,trap};
}
type RankOp="rank"|"dense-rank"|"row-number";
export function rankResult(op:RankOp,scores:number[]):number[]{
 let rank=0,dense=0;
 return scores.map((v,i)=>{if(i===0||v!==scores[i-1]){rank=i+1;dense++}return op==="rank"?rank:op==="dense-rank"?dense:i+1});
}
function rankLab(op:RankOp):Demo{
 const rule=op==="rank"?"Equal scores share a rank; the next rank skips positions.":op==="dense-rank"?"Equal scores share a rank; the next distinct score advances by one.":"Each row has a unique position; ID resolves score ties in this example.";
 return {id:"sql-window-"+op,title:op.toUpperCase().replace("-"," ")+" over ordered scores",purpose:rule,
 controls:[control("second","Second score",0,9,8),control("third","Third score",0,9,8),control("last","Fourth score",0,9,3)],
 trace:({second,third,last})=>{
 const rows=[9,second,third,last].map((score,id)=>({score,id:id+1})).sort((a,b)=>b.score-a.score||a.id-b.id);
 const ranks=rankResult(op,rows.map(r=>r.score)),f:Frame[]=[];
 const state=(n:number)=>rows.map((r,i)=>cell("ID "+r.id,r.score+" → "+(i<n?ranks[i]:"?"),i===n-1));
 f.push(frame("Sort input","Sort descending by score. ID breaks display ties; for rank and dense rank only the score defines peers.",state(0)));
 rows.forEach((r,i)=>f.push(frame("Assign ID "+r.id,rule,state(i+1))));
 return [...f,frame("Window result","Every input row is retained; read the assigned numbers in the displayed order.",state(rows.length),sequence(ranks))];
 },shortcut:rule,trap:op==="row-number"?"Without a unique tie-breaker, row-number assignment among peers can vary.":"Adding ID to the ranking ORDER BY would split score peers."};
}

type Truth="TRUE"|"FALSE"|"UNKNOWN";
const truths:Truth[]=["FALSE","TRUE","UNKNOWN"];
export const sqlNot=(x:Truth):Truth=>x==="UNKNOWN"?x:x==="TRUE"?"FALSE":"TRUE";
export const sqlAnd=(x:Truth,y:Truth):Truth=>x==="FALSE"||y==="FALSE"?"FALSE":x==="UNKNOWN"||y==="UNKNOWN"?"UNKNOWN":"TRUE";
export const sqlOr=(x:Truth,y:Truth):Truth=>x==="TRUE"||y==="TRUE"?"TRUE":x==="UNKNOWN"||y==="UNKNOWN"?"UNKNOWN":"FALSE";
type LogicOp="and"|"or"|"not"|"precedence";
function logicLab(op:LogicOp):Demo{
 const rule=op==="and"?"FALSE dominates AND; otherwise UNKNOWN propagates unless both are TRUE.":op==="or"?"TRUE dominates OR; otherwise UNKNOWN propagates unless both are FALSE.":op==="not"?"NOT leaves UNKNOWN unchanged.":"AND binds before OR unless parentheses specify a different grouping.";
 const controls=[control("a","A (0=false, 1=true, 2=unknown)",0,2,2)];
 if(op!=="not")controls.push(control("b","B (0=false, 1=true, 2=unknown)",0,2,1));
 if(op==="precedence")controls.push(control("c","C (0=false, 1=true, 2=unknown)",0,2,0),control("group","Parenthesize A OR B (1=yes)",0,1,0));
 return {id:"sql-logic-"+op,title:"Evaluate SQL "+op.toUpperCase(),purpose:rule,controls,
 trace:({a,b=0,c=0,group=0})=>{
 const x=truths[a],y=truths[b],z=truths[c];const cells=[cell("A",x),...(op==="not"?[]:[cell("B",y)]),...(op==="precedence"?[cell("C",z)]:[])];
 const f=[frame("Read predicates","A missing comparison can produce UNKNOWN.",cells)];
 let result:Truth;
 if(op==="precedence"){const inner=group?sqlOr(x,y):sqlAnd(y,z);f.push(frame("Evaluate inner expression",group?"Parentheses require A OR B first.":"AND has higher precedence, so evaluate B AND C first.",[...cells,cell("Inner",inner,true)]));result=group?sqlAnd(inner,z):sqlOr(x,inner)}
 else result=op==="and"?sqlAnd(x,y):op==="or"?sqlOr(x,y):sqlNot(x);
 return [...f,frame("Evaluate expression",rule,[...cells,cell("Truth",result,true)]),frame("WHERE decision","Only TRUE passes WHERE. UNKNOWN and FALSE do not.",[cell("Truth",result),cell("Row",result==="TRUE"?"keep":"discard",true)],result)];
 },shortcut:rule,trap:"UNKNOWN is a distinct SQL truth value, not another spelling of FALSE."};
}

type JoinOp="inner-multiplicity"|"left"|"on-filter"|"where-filter"|"anti";
const joinRules:Record<JoinOp,[string,string]>={
 "inner-multiplicity":["An inner join emits one row per matching pair.","Multiple matches multiply rows; a join is not a lookup that always returns one row."],
 left:["A left join retains every left row, adding NULL right columns where no match exists.","Unmatched left rows are not removed by a left join alone."],
 "on-filter":["A right-side ON filter changes which right rows match, while preserving unmatched left rows.","Moving the right-side filter from ON to WHERE can change results."],
 "where-filter":["A null-rejecting WHERE filter removes NULL-extended rows after the left join.","A left join followed by a null-rejecting right-side WHERE may lose unmatched left rows."],
 anti:["A left join followed by IS NULL on a non-null right key identifies left rows with no match.","Testing a nullable right payload can wrongly include matched rows."]
};
export function joinResult(op:JoinOp,secondKey:number,firstScore:number,secondScore:number,threshold:number):string[]{
 const left=[1,2,3],right=[{id:"R1",key:1,score:firstScore},{id:"R2",key:secondKey,score:secondScore}];
 const out:string[]=[];
 for(const l of left){
 const matches=right.filter(r=>r.key===l&&(op!=="on-filter"||r.score>threshold));
 if(!matches.length&&op!=="inner-multiplicity"&&op!=="where-filter")out.push(l+":NULL");
 for(const r of matches)if(op!=="anti"&&(op!=="where-filter"||r.score>threshold))out.push(l+":"+r.id);
 }
 return out;
}
function joinLab(op:JoinOp):Demo{
 const [rule,trap]=joinRules[op],filtered=op==="on-filter"||op==="where-filter";
 return {id:"sql-join-"+op,title:"Trace "+op.replace(/-/g," ")+" join",purpose:rule,
 controls:[control("secondKey","R2 foreign key",1,3,1),...(filtered?[control("firstScore","R1 score",0,9,5),control("secondScore","R2 score",0,9,2),control("threshold","Strict score cutoff",0,9,3)]:[])],
 trace:({secondKey,firstScore=5,secondScore=2,threshold=3})=>{
 const out=joinResult(op,secondKey,firstScore,secondScore,threshold);
 const cells=[...([1,2,3].map(l=>cell("Left key",l))),cell("R1 key/score","1/"+firstScore),cell("R2 key/score",secondKey+"/"+secondScore)];
 const f=[frame("Input relations","Left keys are unique; right keys may repeat. Right IDs are non-null.",cells)];
 for(const l of [1,2,3]){const current=out.filter(v=>v.startsWith(l+":"));f.push(frame("Evaluate left "+l,rule,[...cells,cell("Emitted",sequence(current),true)]))}
 return [...f,frame("Result pairs","Read left key:right ID pairs in teaching order. Actual SQL needs ORDER BY to guarantee order.",out.map(v=>cell("Pair",v)),sequence(out))];
 },shortcut:rule,trap};
}

const byNumber:Readonly<Record<number,Demo>>={
 34:aggregateLab("count-all"),35:aggregateLab("count-value"),36:aggregateLab("count-distinct"),
 37:aggregateLab("sum"),38:aggregateLab("average"),39:aggregateLab("minimum"),40:aggregateLab("maximum"),41:aggregateLab("empty-fallback"),
 66:setLab("union"),67:setLab("union-all"),68:setLab("intersect"),69:setLab("except"),
 86:rankLab("rank"),87:rankLab("dense-rank"),88:rankLab("row-number"),
 22:logicLab("and"),23:logicLab("or"),24:logicLab("not"),25:logicLab("precedence"),
 47:joinLab("inner-multiplicity"),50:joinLab("left"),51:joinLab("on-filter"),52:joinLab("where-filter"),53:joinLab("anti")
};
export const sqlOperationLabs=Object.values(byNumber);
export const sqlOperationBindings:Readonly<Record<string,string>>=Object.fromEntries(Object.entries(byNumber).map(([n,d])=>["kinetic.sql.extension."+n.padStart(3,"0")+".v3",d.id]));
