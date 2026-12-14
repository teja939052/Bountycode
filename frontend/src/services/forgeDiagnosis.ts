// Practice-only inference. No execution, network, grading, or persisted mastery.
export const DIAGNOSTIC_VERSION = 'forge-diagnostic-v1';
export type Case = {input:string;expected:string;actual:string;passed:boolean;error?:string;is_hidden?:boolean;isHidden?:boolean;status?:string};
export type Profile = 'array_max'|'array_min'|'array_sum'|'array_count'|'array_reverse'|'array_sorted_ascending'|'binary_search_membership';
type Rule = {id:string;profile:Profile;title:string;hint:string;probe:string;match:(a:number[],expected:unknown,actual:unknown)=>boolean;control:(a:number[],expected:unknown)=>boolean;clue?:'zero_init'|'one_init'};
export type Diagnosis = {version:string;status:'no_results'|'passed_visible'|'execution_issue'|'unknown'|'candidate'|'ambiguous';observations:string[];candidates:{id:string;title:string;hint:string;probe:string;support:number;controls:number;sourceLines:number[]}[];verified:false};
const profiles:Profile[]=['array_max','array_min','array_sum','array_count','array_reverse','array_sorted_ascending','binary_search_membership'];
const integer=(n:unknown):n is number=>typeof n==='number'&&Number.isSafeInteger(n)&&Math.abs(n)<=2147483647;
const equal=(a:unknown,b:unknown)=>JSON.stringify(a)===JSON.stringify(b);
function parse(s:string):unknown{if(typeof s!=='string'||s.length>50000)return undefined;try{return JSON.parse(s.trim())}catch{return undefined}}
function arrayArg(input:string):number[]|null{
 const p=parse(input);
 if(!Array.isArray(p)||p.length!==1||!Array.isArray(p[0])||p[0].length===0||p[0].length>10000||!p[0].every(integer))return null;
 return p[0];
}
function oracle(profile:Profile,a:number[]):unknown{
 switch(profile){case 'array_max':return Math.max(...a);case 'array_min':return Math.min(...a);case 'array_sum':return a.reduce((s,x)=>s+x,0);case 'array_count':return a.length;case 'array_reverse':return [...a].reverse();case 'array_sorted_ascending':return [...a].sort((x,y)=>x-y);default:return undefined}
}
const rules:Rule[]=[
 {id:'accumulator_zero_max',profile:'array_max',title:'Possible zero-initialized maximum',hint:'Check what your initial maximum represents when every input value is negative.',probe:'Before the loop, what value should represent the largest element seen so far?',match:(a,e,v)=>a.every(x=>x<0)&&e===Math.max(...a)&&v===0,control:(a)=>a.some(x=>x>0),clue:'zero_init'},
 {id:'accumulator_zero_min',profile:'array_min',title:'Possible zero-initialized minimum',hint:'Check what your initial minimum represents when all input values are positive.',probe:'Should an initial minimum be an element of the input or an arbitrary number?',match:(a,e,v)=>a.every(x=>x>0)&&e===Math.min(...a)&&v===0,control:a=>a.some(x=>x<0),clue:'zero_init'},
 {id:'skip_first_sum',profile:'array_sum',title:'Possible omission of the first element',hint:'Trace the first iteration and the index where accumulation begins.',probe:'Which elements have contributed to the accumulator before the second iteration?',match:(a,e,v)=>a[0]!==0&&typeof e==='number'&&v===e-a[0],control:a=>a[0]===0},
 {id:'skip_last_sum',profile:'array_sum',title:'Possible omission of the final element',hint:'Trace the final iteration and verify the loop bound.',probe:'Does the last valid index satisfy the loop condition?',match:(a,e,v)=>a[a.length-1]!==0&&typeof e==='number'&&v===e-a[a.length-1],control:a=>a[a.length-1]===0},
 {id:'count_distinct_instead',profile:'array_count',title:'Possible counting of distinct values instead of elements',hint:'Compare the behavior when a value appears more than once.',probe:'Does the problem count occurrences or distinct values?',match:(a,e,v)=>new Set(a).size<a.length&&e===a.length&&v===new Set(a).size,control:a=>new Set(a).size===a.length},
 {id:'reverse_identity',profile:'array_reverse',title:'Possible missing reversal',hint:'Check how the first and last positions change on a non-palindromic input.',probe:'Where should the element at index zero appear in the result?',match:(a,e,v)=>!equal(a,e)&&equal(a,v),control:a=>equal(a,[...a].reverse())},
 {id:'sort_descending',profile:'array_sorted_ascending',title:'Possible reversed sort direction',hint:'Check which element should appear first after sorting.',probe:'What relationship should adjacent elements satisfy in ascending order?',match:(a,e,v)=>!equal(e,[...a].sort((x,y)=>y-x))&&equal(v,[...a].sort((x,y)=>y-x)),control:a=>new Set(a).size===1}
];
// Conservative lexical clue only, not a parser or proof of control/data flow.
// Strip ordinary comments and strings before looking for assignment tokens.
export function sourceClues(source:string,language:string):number[]{
 if(source.length>120000||!['python','c','cpp','java'].includes(language))return [];
 const pattern=language==='python'?/"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*/g:/\/\*[\s\S]*?\*\/|\/\/[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/g;
 const clean=source.replace(pattern,m=>m.replace(/[^\n]/g,' '));
 const lines:number[]=[];
 clean.split('\n').forEach((line,i)=>{if(/\b[A-Za-z_]\w*\s*=\s*0(?:[uUlL]*)(?=\s*(?:;|,|$))/.test(line))lines.push(i+1)});
 return lines.slice(0,8);
}
export function diagnose(source:string,language:string,cases:Case[],profile?:Profile):Diagnosis{
 const result=(status:Diagnosis['status'],observations:string[]=[],candidates:Diagnosis['candidates']=[]):Diagnosis=>({version:DIAGNOSTIC_VERSION,status,observations,candidates,verified:false});
 const visible=cases.filter(c=>!c.is_hidden&&!c.isHidden&&c.input!=='[HIDDEN]'&&c.expected!=='[HIDDEN]').slice(0,20);
 if(!visible.length)return result('no_results');
 if(visible.some(c=>c.status==='compile_error'||c.status==='runtime_error'||c.status==='timeout'||c.status==='unavailable'||(!c.passed&&!!c.error)))return result('execution_issue',['At least one run reported an execution error. Resolve compiler/runtime issues before interpreting logic.']);
 const failures=visible.filter(c=>!c.passed);
 if(!failures.length)return result('passed_visible',['All observed visible cases passed; unseen cases may still fail.']);
 const observations=[failures.length+' of '+visible.length+' visible cases failed.'];
 // Without an explicit reviewed contract, only describe observations.
 if(!profile||!profiles.includes(profile))return result('unknown',[...observations,'No explicit diagnostic problem contract is available. Compare a failing input with a passing one.']);
 const data=visible.map(c=>({c,a:arrayArg(c.input),e:parse(c.expected),v:parse(c.actual)}));
 if(data.some(x=>!x.a||x.e===undefined||x.v===undefined||!equal(oracle(profile,x.a),x.e)||x.c.passed!==equal(x.e,x.v)))return result('unknown',[...observations,'Observed cases do not match the supported diagnostic contract.']);
 const candidates:Diagnosis['candidates']=[];
 for(const rule of rules.filter(r=>r.profile===profile)){
  const support=data.filter(x=>!x.c.passed&&rule.match(x.a!,x.e,x.v));
  const controls=data.filter(x=>x.c.passed&&rule.control(x.a!,x.e));
  // Require two distinct failing inputs, a passing contrast, and no unexplained failed case.
  if(new Set(support.map(x=>JSON.stringify(x.a))).size<2||!controls.length||support.length!==failures.length)continue;
  candidates.push({id:rule.id,title:rule.title,hint:rule.hint,probe:rule.probe,support:support.length,controls:controls.length,sourceLines:rule.clue==='zero_init'?sourceClues(source,language):[]});
 }
 return result(candidates.length>1?'ambiguous':candidates.length===1?'candidate':'unknown',observations,candidates);
}
// Authored public diagnostic cases, generated from an explicit mathematical contract.
// Never substitute these for official hidden tests.
export function diagnosticCases(profile:Profile):{input:string;expected:string}[]{
 const sets:Partial<Record<Profile,number[][]>>={
 array_max:[[3,8,2,5],[0,0,0],[-8,-3,-5],[-9],[4]],
 array_min:[[-3,-8,2],[0,0,0],[8,3,5],[9],[-4]],
 array_sum:[[3,8,2],[9],[0,2,3],[1,2,0],[-5,7,-2]],
 array_count:[[1,2,3],[1,1,2],[8,8,8],[0]],
 array_reverse:[[1,2,3],[4,5],[1,2,1],[9]],
 array_sorted_ascending:[[3,1,2],[5,-1,0],[1,1],[7]]};
 return (sets[profile]??[]).map(a=>({input:JSON.stringify([a]),expected:JSON.stringify(oracle(profile,a))}));
}
