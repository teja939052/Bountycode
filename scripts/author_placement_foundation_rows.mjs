// Author non-code lessons without inventing employer provenance or grading evidence.
export function buildPlacementRows(domain,specs,audit,existing){
 const prior=new Set(existing.map(r=>r.planning_id)), byId=new Map(audit.map(r=>[r.planning_id,r])), seen=new Set();
 const rows=specs.map(([num,skill,title,concept,example,worked,prompt,answer,distractors,hints,check,checkAnswer,checkDistractors,checkHints,checkWhy,transfer])=>{
  const id=String(num).padStart(3,"0"),pid=domain==="oop"?"expand.oop."+id:"plan."+domain+"."+id;
  if(prior.has(pid)||seen.has(pid))throw Error("duplicate "+pid);seen.add(pid);
  const a=byId.get(pid);if(domain!=="oop"&&(!a||a.domain!==domain||a.topic!==title))throw Error("unmapped "+pid+" "+title);
  const slug="kinetic."+domain+"."+id+".v2";
  const choice=(suffix,question,correct,others,hs,why,pos)=>{
   const options=others.map(String);options.splice(pos,0,String(correct));
   if(options.length!==4||new Set(options).size!==4||hs.length<2||hs.some(x=>!x.trim())||!why.trim())throw Error("invalid choice "+pid);
   return {id:slug+"."+suffix,question,options,correct_index:pos,hints:hs,explanation:why};
  };
  if([title,concept,example,worked,prompt,check,transfer].some(x=>typeof x!=="string"||!x.trim()))throw Error("missing teaching "+pid);
  return {slug,lesson_id:slug,planning_id:pid,version:"1.0.0",skill_id:skill,srs_concept_tag:skill,title,domain,description:concept,difficulty:"beginner",est_minutes:12,xp_reward:0,trust_status:"UNVERIFIED",publication_status:"UNPUBLISHED",teaching_mode:"worked_example",formative_acknowledgment:"feedback_only",learning_objectives:["Explain "+title+" and apply it to a new case.",transfer],concept_explanation:{title,text:concept},worked_example:{title:"Understand through an example",problem:example,explanation:worked},interactive_practice:[choice("practice",prompt,answer,distractors,hints,worked,num%4)],assessment:[choice("check",check,checkAnswer,checkDistractors,checkHints,checkWhy,(num+1)%4)],transfer_task:{title:"Apply independently",problem:transfer},source_provenance:{source:"Original placement-aligned instruction",note:"No claim of actual employer questions."},review_state:"unverified"};
 });
 return rows;
}
