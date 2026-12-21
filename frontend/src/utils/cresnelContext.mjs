// Context-bound formative guidance. No generated claims, grading or progression writes.
const words=s=>String(s??"").toLowerCase().match(/[a-z0-9]+/g)??[];
const stop=new Set("a an the is are was were be been being of for to in on and or it this that with from as at by how what why can could would should do does did i me my you your explain please tell about".split(" "));
const terms=s=>new Set(words(s).filter(w=>w.length>1&&!stop.has(w)));
export function contextFacts(step, feedback, revealedHints=[]){
 if(!step||typeof step!=="object")return [];
 const facts=[];
 const add=(id,label,value)=>{if(typeof value==="string"&&value.trim())facts.push({id,label,text:value.trim().slice(0,4000)})};
 add("concept",step.content?"Current explanation":"Current question",step.content || step.prompt);
 add("example","Current example",step.example);
 add("formula","Current rule",step.formula);
 add("tip","Teaching tip",step.tip);
 // Only feedback already returned and displayed by the normal formative flow.
 add("feedback","Your displayed feedback",feedback);
 // Caller supplies only hints already disclosed to the student, never the entire hidden hint array.
 if(Array.isArray(revealedHints))revealedHints.slice(0,20).forEach((hint,i)=>add("hint-"+i,"Revealed hint "+(i+1),hint));
 return facts;
}
export function answerDoubt(facts,question,kind="search"){
 const list=Array.isArray(facts)?facts.filter(f=>f&&typeof f.text==="string"&&typeof f.id==="string"): [];
 if(!list.length)return {status:"unavailable",message:"No explanation is available for this step. Return to the concept or ask after completing the activity.",fact_ids:[]};
 let found;
 if(kind==="concept")found=list.find(f=>f.id==="concept");
 else if(kind==="example")found=list.find(f=>f.id==="example")??list.find(f=>f.id==="formula");
 else if(kind==="feedback")found=list.find(f=>f.id==="feedback")??list.find(f=>f.id==="tip");
 else if(kind==="hint")found=[...list].reverse().find(f=>f.id.startsWith("hint-"));
 else if(kind==="search"){
  const q=terms(String(question??"").slice(0,500));
  if(q.size){
   const ranked=list.map(f=>({f,score:[...q].filter(w=>terms(f.text).has(w)).length})).filter(x=>x.score>=Math.min(2,q.size)).sort((x,y)=>y.score-x.score);
   found=ranked[0]?.f;
  }
 }
 if(!found)return {status:"unavailable",message:"I couldn't match that doubt to the visible study material. Try a specific term from this step, or use the concept or example option.",fact_ids:[]};
 return {status:"authored_reference",message:found.text,fact_ids:[found.id],label:found.label};
}
export function guideFocus(context,localFeedback){
 if(localFeedback===false)return {mode:"review",text:"Revisit the current reasoning before trying again. One formative answer does not establish a misconception."};
 if(context?.status==="preview_only")return {mode:"preview",text:"This is formative review material. It does not establish mastery."};
 if(!context||!context.mastery||!Number.isInteger(context.mastery.recorded_attempts)||context.mastery.recorded_attempts<3)return {mode:"foundation",text:"Start with the explanation and one example. There is not enough recorded evidence to infer your level."};
 if(Number.isInteger(context.open_repair_count)&&context.open_repair_count>0)return {mode:"repair",text:"A recorded repair mission is open for this skill. Use the independent-learning handoff when you finish this concept."};
 if(["level_3","level_4","level_5"].includes(context.mastery.level))return {mode:"apply",text:"Your recorded skill level supports trying the example before reviewing the explanation. Follow the normal progression gates."};
 return {mode:"guided",text:"Use the worked example, then compare your reasoning with the formative feedback."};
}
export function routeWindow(titles,current){
 if(!Array.isArray(titles)||!titles.length||!Number.isInteger(current)||current<0||current>=titles.length)return null;
 return {index:current,total:titles.length,progress:titles.length===1?0:100*current/(titles.length-1),previous:current>0?titles[current-1]:null,current:titles[current],next:current+1<titles.length?titles[current+1]:null};
}

// Animate adjacent progression only. Resume, reset and lesson changes must snap.
export function routeMotion(previous,current,total){
 if(!Number.isInteger(previous)||!Number.isInteger(current)||!Number.isInteger(total)||total<1||previous<0||previous>=total||current<0||current>=total)return {direction:"still",animate:false};
 const delta=current-previous;
 return {direction:delta===1?"forward":delta===-1?"backward":"still",animate:Math.abs(delta)===1};
}

// Use only the confirmed formative DTO. Never inspect arbitrary source or hidden keys.
export function practiceContextFacts(view){
 if(!view||view.mode!=="formative"||!view.question||typeof view.question.prompt!=="string")return [];
 const accepted=view.result?.status==="accepted";
 const facts=contextFacts({},accepted?view.result.feedback:undefined,view.hints);
 const add=(id,label,value)=>{if(typeof value==="string"&&value.trim())facts.push({id,label,text:value.trim().slice(0,4000)})};
 add("concept","Current question",view.question.prompt);
 const visibleFrames=(id,label,frames)=>{
  if(!Array.isArray(frames))return;
  for(const [index,frame] of frames.slice(0,4).entries()){
   if(!frame||typeof frame.caption!=="string"||!Array.isArray(frame.cells))continue;
   const cells=frame.cells.slice(0,12).filter(c=>c&&typeof c.label==="string"&&typeof c.value==="string");
   add(id,`${label} ${index+1}`,[frame.caption,...cells.map(c=>`${c.label}: ${c.value}`)].join("\n"));
  }
 };

 if(!view.result){
  add("example","Visible problem context",view.question.context);
  add("tip","Visible problem illustration",view.visuals?.neutral?.caption);
  visibleFrames("tip","Given visual",view.visuals?.neutral_sequence);
  const unlocked=Array.isArray(view.hints)?view.hints.length:0;
  if(Array.isArray(view.visuals?.hint_sequences))for(const [i,sequence] of view.visuals.hint_sequences.slice(0,Math.min(unlocked,6)).entries()){
   visibleFrames("tip",`Revealed hint ${i+1} visual`,sequence);
  }
 }
 if(accepted){
  add("tip","Displayed choice feedback",view.review?.option_feedback);
  add("example","Displayed correct choice",view.review?.correct?.text);
  visibleFrames("tip","Authorized worked explanation",view.visuals?.solution_sequence);
 }
 return facts;
}
