// Read-only, explicit-source inventory. No release authority or learner data.
export const TARGETS=Object.freeze({dsa:2000,c:400,cpp:400,python:400,java:400,quant:1500,logical:1200,verbal:700,pseudocode:900,sql_dbms:700,os:350,networking:350,software_engineering:300,interview:400});
const first="app/data/intake/questions _json_files/",extra="app/data/intake/New folder/";
export const SOURCES=[
 [first+"BountyCode_Aptitude_1000.json","mixed_aptitude"],[extra+"BountyCode_QA_451_1000.json","quant"],[extra+"BountyCode_LR_351_1200.json","logical"],[extra+"BountyCode_VA_201_700.json","verbal"],
 [first+"BountyCode_C_300.json","c"],[extra+"BountyCode_C_Additional_100.json","c"],[first+"BountyCode_CPP_300 (1).json","cpp"],[extra+"BountyCode_CPP_Additional_100.json","cpp"],
 [first+"BountyCode_Python_300.json","python"],[extra+"BountyCode_Python_Additional_100.json","python"],[first+"BountyCode_Java_300.json","java"],[extra+"BountyCode_Java_Additional_100.json","java"],
 [first+"BountyCode_DSA_500_Complete_Code_Draft.json","dsa"],[first+"BountyCode_Pseudocode_300.json","pseudocode"],[first+"pseudocode_generated_v2.json","pseudocode"],
 [first+"BountyCode_DBMS_250.json","sql_dbms"],[extra+"BountyCode_DBMS_Additional_50.json","sql_dbms"],[first+"BountyCode_SQL_300_Rebuilt.json","sql_dbms"],[extra+"BountyCode_SQL_Additional_100.json","sql_dbms"],
 [first+"BountyCode_OS_200.json","os"],[extra+"BountyCode_OS_Additional_150.json","os"],[first+"BountyCode_CN_200.json","networking"],[extra+"BountyCode_CN_Additional_150.json","networking"],
 [first+"BountyCode_Software_Engineering_100.json","software_engineering"],[extra+"BountyCode_SE_Additional_200.json","software_engineering"],[first+"BountyCode_OOP_150.json","unallocated"],["app/data/interview_practice_bank.json","interview"],["app/data/intake/interview_depth_batch_01.json","interview"],["app/data/intake/interview_recovery_batch_02.json","interview"]
];
export const parametricSource=batch=>["app/data/intake/cresnel_v1/parametric/batch_"+String(batch).padStart(2,"0")+".json","parametric"];
const nonblank=x=>typeof x==="string"&&x.trim().length>0;
const norm=x=>x.replace(/\r\n?/g,"\n").trim();
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
export function records(raw){
 if(Array.isArray(raw))return raw;
 if(obj(raw)&&Array.isArray(raw.questions))return raw.questions;
 if(obj(raw)&&obj(raw.sections))return Object.values(raw.sections).flatMap(records);
 throw Error("Unsupported bank envelope");
}
function domainFor(q,sourceDomain){
 if(sourceDomain==="mixed_aptitude"){
  const key=String(q.section??"").toLowerCase().replace(/[ -]/g,"_");
  return ({quantitative_aptitude:"quant",logical_reasoning:"logical",verbal_ability:"verbal"})[key]??"unallocated";
 }
 if(sourceDomain==="parametric"){
  const lang=q.language;
  if(["c","cpp","python","java"].includes(lang))return lang;
  const d=String(q.skill_id??"").split(".")[0];
  return ({dsa:"dsa",aptitude:"quant",reasoning:"logical",verbal:"verbal",pseudocode:"pseudocode",sql:"sql_dbms",os:"os",networking:"networking",software_engineering:"software_engineering",interview:"interview"})[d]??"unallocated";
 }
 return sourceDomain;
}
export function choiceStatus(q){
 if(q.options===undefined||q.options===null||(Array.isArray(q.options)&&q.options.length===0&&["coding_lab","coding","short_answer","exact_response","interview","behavioral","hr","coding_problem_specification","output_prediction","code_repair","debugging"].includes(q.question_type??q.type)))return "not_choice";
 const opts=Array.isArray(q.options)?q.options:obj(q.options)?Object.entries(q.options).sort(([a],[b])=>a.localeCompare(b)).map(([id,text])=>({id,text})):null;
 if(!opts||opts.length<2||opts.length>10)return "invalid_options";
 const labels=opts.map((x,i)=>obj(x)?x.id??String.fromCharCode(65+i):String.fromCharCode(65+i));
 const values=opts.map(x=>obj(x)?x.text:x);
 if(values.some(x=>!nonblank(x))||new Set(values.map(x=>x.trim().toLowerCase())).size!==values.length||new Set(labels).size!==labels.length)return "invalid_options";
 const keys=[];
 for(const field of ["correct_option_id","answer_key"]){
  if(q[field]!==undefined&&q[field]!==null){const ix=labels.indexOf(q[field]);if(ix<0)return "invalid_key";keys.push(ix);}
 }
 if(q.correct_index!==undefined&&q.correct_index!==null){if(!Number.isInteger(q.correct_index)||q.correct_index<0||q.correct_index>=values.length)return "invalid_key";keys.push(q.correct_index);}
 for(const field of ["correct_answer","answer","answer_text"]){
  if(q[field]===undefined||q[field]===null)continue;
  const v=q[field];if(typeof v!=="string")return "invalid_key";
  const matches=values.flatMap((x,i)=>x.trim()===v.trim()?[i]:[]);
  // A legacy answer may explicitly be a label. Ambiguous label/text is not guessed.
  if(field==="answer"&&labels.includes(v)){
   const ix=labels.indexOf(v);
   if(matches.length&&matches.some(j=>j!==ix)){
    // A separate explicit answer key can disambiguate literal letter text.
    // Do not resolve a label/text collision without consistent independent keys.
    if(q.answer_key===undefined||matches.length!==1||!keys.length||keys.some(j=>j!==matches[0]))return "invalid_key";
    keys.push(matches[0]);
   }else keys.push(ix);
  }
  else {if(matches.length!==1)return "invalid_key";keys.push(matches[0]);}
 }
 keys.push(...opts.flatMap((x,i)=>obj(x)&&x.is_correct===true?[i]:[]));
 return !keys.length?"missing_key":new Set(keys).size===1?"consistent_key":"conflicting_key";
}
const empty=()=>({raw:0,missing_id:0,missing_prompt:0,missing_explanation:0,missing_hints:0,missing_difficulty:0,missing_skill_label:0,choice_consistent:0,choice_blocked:0,non_choice:0,visual_draft_present:0,four_language_reference_present:0,contract_and_tests_present:0,declared_company_tags:0,exact_prompt_repeat_records:0,duplicate_id_records:0,unique_structural_candidates:0});
const inc=(m,k,v)=>{m[k]=(m[k]??0)+v;};
export function audit(inputs,{includeReviewQueue=false}={}){
 const domains=Object.fromEntries([...Object.keys(TARGETS),"unallocated"].map(x=>[x,empty()])),banks=[],rows=[],ids=new Map(),prompts=new Map();
 for(const input of inputs){
  const summary=empty(),bank={path:input.path,domain:input.domain,source_blob:input.sha??null,summary};
  banks.push(bank);
  if(input.error){bank.error=String(input.error);continue;}
  let list;try{list=records(input.payload);}catch(e){bank.error=String(e);continue;}
  for(const [sourceIndex,q] of list.entries()){
   const valid=obj(q),domain=valid?domainFor(q,input.domain):"unallocated",stats=domains[domain]??domains.unallocated;
   const add=k=>{inc(summary,k,1);inc(stats,k,1);};add("raw");
   if(!valid){add("missing_id");add("missing_prompt");continue;}
   const id=nonblank(q.id)?q.id.trim():null,rawPrompt=q.question??q.prompt??q.text??q.problem_statement,prompt=nonblank(rawPrompt)?norm(rawPrompt):null;
   const explanation=[q.explanation,q.solution,q.solution?.explanation,q.reference_solution?.explanation,q.reference_approach].some(nonblank);
   const choice=choiceStatus(q);
   if(!id)add("missing_id");if(!prompt)add("missing_prompt");if(!explanation)add("missing_explanation");
   if(!Array.isArray(q.hints)||!q.hints.some(nonblank))add("missing_hints");
   if(!nonblank(q.difficulty))add("missing_difficulty");
   if(![q.skill_id,q.canonical_skill_id,q.canonical_skill].some(nonblank))add("missing_skill_label");
   if(choice==="consistent_key")add("choice_consistent");else if(choice==="not_choice")add("non_choice");else add("choice_blocked");
   if(obj(q.proposed_practice_visuals)||obj(q.practice_visuals))add("visual_draft_present");
   if(["c","cpp","python","java"].every(l=>nonblank(q.reference_implementations?.[l])||nonblank(q.reference_implementations?.[l]?.code)||nonblank(q.reference_implementations?.[l]?.source)))add("four_language_reference_present");
   if(nonblank(q.workbook_function_contract)&&Array.isArray(q.workbook_function_tests)&&q.workbook_function_tests.length>0)add("contract_and_tests_present");
   if([q.companies,q.company,q.company_associations,q.company_tags].some(x=>nonblank(x)||Array.isArray(x)&&x.length))add("declared_company_tags");
   const actions=[];
   if(!id||!prompt)actions.push("identity_or_prompt_review");
   if(!explanation)actions.push("explanation_review");
   if(choice==="not_choice")actions.push("format_and_independent_judge_review");
   else if(choice!=="consistent_key")actions.push("grading_key_review");
   if(!Array.isArray(q.hints)||!q.hints.some(nonblank))actions.push("progressive_hint_review");
   if(!nonblank(q.difficulty))actions.push("difficulty_review");
   if(![q.skill_id,q.canonical_skill_id,q.canonical_skill].some(nonblank))actions.push("canonical_skill_review");
   if(!obj(q.proposed_practice_visuals)&&!obj(q.practice_visuals))actions.push("question_visual_authoring");
   else actions.push("question_visual_review");
   if(input.domain==="parametric"||obj(q.practice_walkthrough)||obj(q.proposed_practice_walkthrough))actions.push("solution_walkthrough_review");
   else actions.push("solution_walkthrough_authoring");
   if([q.companies,q.company,q.company_associations,q.company_tags].some(x=>nonblank(x)||Array.isArray(x)&&x.length))actions.push("company_provenance_review");
   actions.push("independent_human_review");
   const row={id,prompt,domain,summary,stats,structural:!!(id&&prompt&&explanation&&choice==="consistent_key"),
    ...(includeReviewQueue?{reference:{source:input.path,source_blob:input.sha??null,source_index:sourceIndex,id,domain,actions}}:{})};rows.push(row);
   if(id){if(!ids.has(id))ids.set(id,[]);ids.get(id).push(row);}
   // Case and internal whitespace are preserved: this is only an exact-stem screen, not semantic deduplication.
   if(prompt){if(!prompts.has(prompt))prompts.set(prompt,[]);prompts.get(prompt).push(row);}
  }
 }
 for(const r of rows){
  const duplicateId=r.id&&ids.get(r.id).length>1,duplicatePrompt=r.prompt&&prompts.get(r.prompt).length>1;
  const add=k=>{inc(r.summary,k,1);inc(r.stats,k,1);};
  if(duplicateId){add("duplicate_id_records");r.reference?.actions.push("duplicate_id_review");}
  if(duplicatePrompt){add("exact_prompt_repeat_records");r.reference?.actions.push("duplicate_prompt_review");}
  if(r.structural&&!duplicateId&&!duplicatePrompt)add("unique_structural_candidates");
 }
 return {schema:1,scope:"explicit offline intake; no approval, runtime or semantic correctness claims",targets:TARGETS,banks,domains,
   totals:Object.keys(empty()).reduce((o,k)=>(o[k]=Object.values(domains).reduce((n,d)=>n+d[k],0),o),{}),
   distinct_ids:ids.size,exact_prompt_groups:prompts.size,failed_sources:banks.filter(b=>b.error).length,
   release_count:null,release_gap:null,
   ...(includeReviewQueue?{review_queue:rows.map(r=>r.reference)}:{}),
   limitations:["Duplicate records are all flagged, not silently merged.","Skill labels and company tags are not verified mappings or employer evidence.","Structural candidates are MCQs with consistent explicit keys and explanations, not verified answers.","Non-choice and coding formats require independent format/runtime review.","A live canonical release audit is required to measure the 10,000 target."]};
}
