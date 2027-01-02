// Bounded SQL scalar, ordering and aggregate examples; not arbitrary SQL execution.
const integer=v=>{const n=Number(v);if(!String(v).trim()||!Number.isSafeInteger(n)||Math.abs(n)>10000)throw Error('Use integers from -10000 to 10000.');return n;};
const nullable=v=>String(v).trim().toUpperCase()==='NULL'?null:integer(v);
function nums(raw,size){const s=String(raw).trim(),a=s?s.split(',').map(nullable):[];if(a.length>12||(size!==undefined&&a.length!==size))throw Error('Use '+(size??'up to 12')+' integer/NULL values.');return a;}
const show=a=>a.map(v=>v===null?'NULL':String(v)).join(',')||'empty';
function nonNull(raw){const a=nums(raw);if(!a.length||a.includes(null))throw Error('Use 1–12 non-null integers.');return a;}
const truth=v=>v===null?'UNKNOWN':v?'TRUE':'FALSE';
const and=(a,b)=>a===false||b===false?false:a===null||b===null?null:true;
const or=(a,b)=>a===true||b===true?true:a===null||b===null?null:false;
const cmp=(a,b,fn)=>a===null||b===null?null:fn(a,b);
function logic(raw,n){const a=String(raw).toUpperCase().split(',').map(v=>v.trim());if(a.length!==n||a.some(v=>!['TRUE','FALSE','UNKNOWN'].includes(v)))throw Error('Use '+n+' truth values.');return a.map(v=>v==='UNKNOWN'?null:v==='TRUE');}
const step=(title,detail,values)=>({title,detail,cells:Object.entries(values).map(([label,value])=>({label,value:String(value??'NULL')}))});
const trace=(title,before,detail,after,result)=>({frames:[step(title,'Inspect the query inputs.',before),step('Evaluate query',detail,after)],result});
const predicate=(title,before,result)=>trace(title,before,'SQL WHERE keeps only TRUE; FALSE and UNKNOWN are excluded.',{Predicate:truth(result),Where:result===true?'kept':'excluded'},truth(result));
function parts(raw){const a=String(raw).split(';');if(a.length!==2)throw Error('Separate parameter and rows with semicolon.');return a;}
function splitCount(raw){const [n,a]=parts(raw),v=integer(n);if(v<0||v>12)throw Error('Use count 0–12.');return [v,a];}
function keyed(raw){const a=String(raw).split(',').map(row=>{const v=row.split(':');if(v.length!==2)throw Error('Use id:value.');return v.map(integer);});if(a.length>12||new Set(a.map(x=>x[0])).size!==a.length)throw Error('Use up to 12 unique IDs.');return a;}
function measure(a,mode){const observed=a.filter(x=>x!==null),sum=observed.reduce((s,v)=>s+v,0);switch(mode){case 'countAll':return a.length;case 'count':return observed.length;case 'distinct':return new Set(observed).size;case 'sum':return observed.length?sum:null;case 'avg':return observed.length?sum/observed.length:null;case 'min':return observed.length?Math.min(...observed):null;case 'max':return observed.length?Math.max(...observed):null;case 'fallback':return sum;default:throw Error('Unknown aggregate.');}}
function aggregate(input,mode){const rows=nums(input.state),r=measure(rows,mode);return trace('Read input rows',{Values:show(rows),Rows:rows.length},'COUNT(*) counts rows; expression aggregates ignore NULL. Empty non-count aggregates return NULL unless explicitly coalesced.',{Observed:rows.filter(x=>x!==null).length,Aggregate:mode,Result:r},r??'NULL');}
function grouped(input,mode){const [n,a]=parts(input.state),threshold=integer(n),groups=new Map(),rows=a.split(',');if(rows.length>12)throw Error('Use at most 12 rows.');for(const row of rows){const [g,v,...rest]=row.split(':');if(rest.length||!g||!/^[A-Za-z][A-Za-z0-9_]{0,10}$/.test(g)||v===undefined)throw Error('Use group:value.');const x=nullable(v);if(mode==='prefilter'&&(x===null||x<threshold))continue;if(!groups.has(g))groups.set(g,[]);groups.get(g).push(x);}const results=[...groups].map(([g,v])=>[g,measure(v,mode==='prefilter'?'countAll':mode)]),kept=results.filter(([,v])=>mode==='prefilter'||(v!==null&&v>=threshold));return trace('Read group inputs',{Rows:a,Threshold:threshold},mode==='prefilter'?'WHERE removes rows before grouping.':'HAVING evaluates aggregated groups; UNKNOWN is excluded.',{Aggregates:results.map(x=>x[0]+':'+(x[1]??'NULL')).join(',')||'none',Kept:kept.map(x=>x[0]).join(',')||'none'},kept.length);}
export const sqlProjectionModels={
 sqlProjection014(input){const a=String(input.state).trim();if(!/^[a-zA-Z_][a-zA-Z0-9_]{0,30}$/.test(a))throw Error('Use a simple identifier.');return trace('Project amount',{SourceColumn:'amount',Value:20},'AS changes the output label, not the source schema.',{OutputColumn:a},a);},
 sqlProjection015(input){const [a,b]=nums(input.state,2),r=a===null||b===null?null:a*b;return trace('Project arithmetic',{Price:a,Quantity:b},'Ordinary multiplication propagates NULL.',{Total:r},r??'NULL');},
 sqlProjection016(input){const [n]=nums(input.state,1),r=n!==null&&n>=90?'high':n!==null&&n>=60?'pass':'other';return trace('CASE branches',{Score:n},'The first TRUE condition wins; UNKNOWN is not TRUE.',{Label:r},r);},
 sqlProjection017(input){const a=nums(input.state),r=a.find(x=>x!==null)??null;return trace('COALESCE arguments',{Arguments:show(a)},'Zero is a non-NULL value; stop at the first non-NULL argument.',{Output:r},r??'NULL');},
 sqlProjection018(input){const [v,l,h]=nums(input.state,3),r=and(cmp(v,l,(a,b)=>a>=b),cmp(v,h,(a,b)=>a<=b));return predicate('BETWEEN',{Value:v,Low:l,High:h},r);},
 sqlProjection019(input){const [v,...a]=nums(input.state);if(!a.length)throw Error('Enter at least one list member.');const r=a.map(x=>cmp(v,x,(a,b)=>a===b)).reduce(or,false);return predicate('IN',{Value:v,List:show(a)},r);},
 sqlProjection020(input){const a=String(input.state).split(',');if(a.length!==2||a.some(x=>x.length>50||x.includes('\\')))throw Error('Use two strings up to 50 characters; no backslash.');const [v,p]=a,chars=[...v];let dp=Array(chars.length+1).fill(false);dp[0]=true;for(const token of p){const next=Array(chars.length+1).fill(false);next[0]=token==='%'&&dp[0];for(let j=1;j<=chars.length;j++)next[j]=token==='%'?(dp[j]||next[j-1]):dp[j-1]&&(token==='_'||token===chars[j-1]);dp=next;}return predicate('LIKE',{Text:v,Pattern:p},dp[chars.length]);},
 sqlProjection021(input){const [v]=nums(input.state,1);return trace('Inspect missing value',{Value:v},'IS NULL is a true/false predicate; equality to NULL is UNKNOWN.',{'IS NULL':truth(v===null),'= NULL':'UNKNOWN'},truth(v===null));},
 sqlProjection022(input){const [a,b]=logic(input.state,2);return predicate('AND',{A:truth(a),B:truth(b)},and(a,b));},
 sqlProjection023(input){const [a,b]=logic(input.state,2);return predicate('OR',{A:truth(a),B:truth(b)},or(a,b));},
 sqlProjection024(input){const [a]=logic(input.state,1);return predicate('NOT',{A:truth(a)},a===null?null:!a);},
 sqlProjection025(input){const [a,b,c]=logic(input.state,3),r=or(a,and(b,c)),s=and(or(a,b),c);return trace('Logical precedence',{A:truth(a),B:truth(b),C:truth(c)},'AND binds before OR; parentheses override precedence.',{Default:truth(r),Grouped:truth(s)},truth(r));},
 sqlProjection026(input){const a=nonNull(input.state),out=[...a].sort((x,y)=>y-x);return trace('Sort values',{Input:show(a)},'DESC puts greater numeric values first.',{Sorted:show(out)},show(out));},
 sqlProjection027(input){const a=keyed(input.state),out=[...a].sort((x,y)=>y[1]-x[1]||x[0]-y[0]);return trace('Sort two keys',{Rows:input.state},'Secondary unique ID makes ordering total.',{IDs:show(out.map(x=>x[0]))},show(out.map(x=>x[0])));},
 sqlProjection028(input){const a=nums(input.state),out=[...a].sort((x,y)=>x===null?y===null?0:1:y===null?-1:x-y);return trace('Sort with explicit null placement',{Input:show(a)},'NULLS LAST places missing values after observed values.',{Sorted:show(out)},show(out));},
 sqlProjection029(input){const a=keyed(input.state),out=a.map(([id,p])=>[id,2*p]).sort((x,y)=>y[1]-x[1]||x[0]-y[0]);return trace('Compute output alias',{Rows:input.state},'ORDER BY may use a select-list alias.',{Totals:out.map(x=>x.join(':')).join(',')},show(out.map(x=>x[0])));},
 sqlProjection030(input){const [n,a]=splitCount(input.state),out=nonNull(a).sort((x,y)=>x-y).slice(0,n);return trace('Order before limiting',{Input:a,Limit:n},'FETCH FIRST caps the ordered result.',{Rows:show(out)},show(out));},
 sqlProjection031(input){const [n,a]=splitCount(input.state),out=nonNull(a).sort((x,y)=>x-y).slice(n);return trace('Order before offset',{Input:a,Offset:n},'OFFSET skips a prefix of the ordered result.',{Rows:show(out)},show(out));},
 sqlProjection032(input){const [raw,a]=parts(input.state),last=integer(raw),ids=nonNull(a);if(new Set(ids).size!==ids.length)throw Error('Use unique IDs.');const out=ids.filter(x=>x>last).sort((x,y)=>x-y).slice(0,2);return trace('Resume unique key',{Last:last,IDs:a},'WHERE id > last ORDER BY id FETCH FIRST 2 ROWS ONLY.',{Page:show(out)},show(out));},
 sqlProjection033(input){const [n,a]=splitCount(input.state);if(!n)throw Error('Use positive limit.');const scores=nonNull(a).sort((x,y)=>y-x),cut=scores[n-1],out=cut===undefined?scores:scores.filter(x=>x>=cut);return trace('Find cutoff score',{Limit:n,Scores:show(scores)},'Include every peer of the last included sort key.',{Cutoff:cut??'none',Rows:show(out)},out.length);},
 sqlProjection034(input){return aggregate(input,'countAll');},
 sqlProjection035(input){return aggregate(input,'count');},
 sqlProjection036(input){return aggregate(input,'distinct');},
 sqlProjection037(input){return aggregate(input,'sum');},
 sqlProjection038(input){return aggregate(input,'avg');},
 sqlProjection039(input){return aggregate(input,'min');},
 sqlProjection040(input){return aggregate(input,'max');},
 sqlProjection041(input){return aggregate(input,'fallback');},
 sqlProjection042(input){return grouped(input,'countAll');},
 sqlProjection043(input){return grouped(input,'sum');},
 sqlProjection044(input){return grouped(input,'avg');},
 sqlProjection045(input){return grouped(input,'prefilter');},
};
