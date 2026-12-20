import test from "node:test";
import assert from "node:assert/strict";
import {generate} from "./golden_parametric.mjs";
test("186 deterministic unpublished review batches with unique prompts",()=>{
 const all=generate().flatMap(b=>b.questions);
 assert.equal(all.length,3720);
 assert.equal(new Set(all.map(q=>q.id)).size,3720);
 assert.equal(new Set(all.map(q=>q.question)).size,3720);
 assert.equal(new Set(all.map(q=>q.family)).size,186);
 assert.deepEqual(generate(),generate());
 for(const q of all){
  assert.equal(q.options[q.correct_index],q.correct_answer);
  assert.equal(new Set(q.options).size,q.options.length);
  assert.equal(q.assessment_only,false);
  assert.equal(q.review_state,"unverified");
  assert.equal(q.trust_status,"UNVERIFIED");
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
  assert.ok(!("practice_visuals" in q));
  assert.ok(!("cognitive_mapping" in q));
 }
});
test("bounded candidate count",()=>{assert.throws(()=>generate(21));assert.throws(()=>generate(0));});

test("language-specific content has exact language binding and integer-copy preview conceals b",()=>{
 const batches=generate();
 const languages=["java","c","cpp","python","java"];
 for(let i=0;i<languages.length;i++)for(const q of batches[i].questions)assert.equal(q.language,languages[i]);
 for(const q of batches[0].questions)assert.equal(q.proposed_practice_visuals.neutral.cells.find(c=>c.label==="b").value,"?");
});

// Recovery regression: checked-in intake must exactly match deterministic generation.
import {readFileSync,readdirSync} from "node:fs";
const intake=new URL("../app/data/intake/cresnel_v1/parametric/",import.meta.url);
test("committed intake is exactly reproducible and remains quarantined",()=>{
 const expected=generate();
 const names=expected.map(b=>"batch_"+String(b.batch).padStart(2,"0")+".json");
 assert.deepEqual(readdirSync(intake).filter(n=>n.endsWith(".json")).sort(),[...names].sort());
 for(let i=0;i<names.length;i++){
  const actual=JSON.parse(readFileSync(new URL(names[i],intake),"utf8"));
  assert.deepEqual(actual,expected[i]);
  assert.equal(actual.release_status,"UNVERIFIED_UNPUBLISHED");
  for(const q of actual.questions){
   assert.deepEqual(q.companies,[]);
   assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.equal(q.family,actual.family);
  }
 }
});


test("new cross-domain families remain distinct formative intake",()=>{
 const fresh=generate().slice(10,20);
 assert.equal(fresh.length,10);
 assert.equal(new Set(fresh.flatMap(b=>b.questions.map(q=>q.skill_id))).size,10);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.deepEqual(q.companies,[]);
  assert.ok(!("cognitive_mapping" in q));
 }
});


test("programming and computational-thinking extensions remain formative",()=>{
 const fresh=generate().slice(20,26);
 assert.equal(fresh.length,6);
 assert.equal(new Set(fresh.flatMap(b=>b.questions.map(q=>q.skill_id))).size,6);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("DSA extensions retain distinct formative families",()=>{
 const fresh=generate().slice(26,36);
 assert.equal(fresh.length,10);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("aptitude, reasoning and verbal extensions retain distinct formative families",()=>{
 const fresh=generate().slice(36,56);
 assert.equal(fresh.length,20);
 assert.equal(fresh.flatMap(b=>b.questions).length,400);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("core CS extensions remain formative and quarantined",()=>{
 const fresh=generate().slice(56,76);
 assert.equal(fresh.length,20);
 assert.equal(fresh.flatMap(b=>b.questions).length,400);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


// Independent reference calculations use displayed problem data, not the generator's oracle field.
function referenceAnswer(q){
 const cells=Object.fromEntries(q.proposed_practice_visuals.neutral.cells.map(c=>[c.label,c.value]));
 const numbers=s=>s.split(", ").map(Number);
 const n=k=>Number(cells[k]);
 const family=q.family.replace("parametric:","");
 switch(family){
  case "lower-bound-first":return String(numbers(cells.Array).filter(x=>x<n("Target")).length);
  case "bubble-inversion-swaps":{
   const a=numbers(cells.Input);let swaps=0;
   for(let i=1;i<a.length;i++){let j=i;while(j>0&&a[j-1]>a[j]){[a[j-1],a[j]]=[a[j],a[j-1]];j--;swaps++;}}
   return String(swaps);
  }
  case "dfs-branch-order":{
   const edges=cells.Edges.split(", ").map(e=>e.split("-").map(Number)),seen=new Set(),stack=[n("Start")];
   while(stack.length){const v=stack.pop();if(seen.has(v))continue;seen.add(v);const next=edges.flatMap(([a,b])=>a===v?[b]:b===v?[a]:[]).sort((a,b)=>b-a);stack.push(...next);}
   return [...seen].join(", ");
  }
  case "queen-diagonal-conflict":{
   const [r,c]=cells["Queen A"].split(",").map(Number),[s,d]=cells["Queen B"].split(",").map(Number);
   return r+c===s+d||r-c===s-d?"Diagonal conflict":"No conflict";
  }
  case "heap-second-minimum":{const a=numbers(cells.Inserted);a.splice(a.indexOf(Math.min(...a)),1);return String(Math.min(...a));}
  case "linked-list-reverse-prefix":{const a=numbers(cells.List),k=n("Prefix length");for(let i=0;i<Math.floor(k/2);i++)[a[i],a[k-1-i]]=[a[k-1-i],a[i]];return a.join(", ");}
  case "python-alias-append":{const match=q.question.match(/b\.append\((\d+)\); c\.append\((\d+)\)/);return cells["a initially"]+", "+match[1]+" | "+cells["a initially"]+", "+match[2];}
  case "c-bit-clear":{const bits=n("x").toString(2).split("").reverse();bits[n("Bit index")]="0";return String(parseInt(bits.reverse().join(""),2));}
  case "cpp-reference-copy":{const match=q.question.match(/r=(\d+); b=(\d+);/);return String(Number(match[1])+Number(match[2]));}
  case "java-overload-widening":return q.question.match(/f\(long x\)\{return (\d+);\}/)[1];
  case "pseudo-triangular-iterations":{const k=n("Outer iterations");return String(Array.from({length:k},(_,i)=>i+1).reduce((a,b)=>a+b,0));}
  case "sql-having-threshold":return String(numbers(cells["Group sizes"]).reduce((a,b)=>a+Number(b>=n("Threshold")),0));
  case "sql-null-three-valued":return String(cells.Values.split(", ").filter(v=>v!=="NULL"&&Number(v)!==n("Target")).length);
  case "normalization-update-count":return cells.Customers;
  case "index-comparison-count":{let size=n("Keys"),count=0;while(size>0){size=Math.floor(size/2);count++;}return String(count);}
  case "weighted-group-mean":{const [a,x]=cells.A.split(" × ").map(Number),[b,y]=cells.B.split(" × ").map(Number);return String(x+(y-x)*b/(a+b));}
  case "reasoning-contrapositive":return q.question.match(/badge\. (\w+) did not/)[1]+" did not qualify.";
  case "verbal-qualified-inference":return cells["Survey completions"]+" participants completed the optional survey.";
  case "sjf-nonpreemptive-wait":{const [a,...others]=numbers(cells["Bursts A,B,C"]);return String(others.filter(b=>b<a).reduce((x,y)=>x+y,0));}
  case "direct-mapped-cache-index":{const bits=Math.log2(n("Lines"));return String(parseInt(n("Block").toString(2).slice(-bits),2));}
  default:throw Error("Unknown depth family: "+family);
 }
}
test("depth expansion has 400 reference-checked formative candidates and honest draft difficulty",()=>{
 const fresh=generate().slice(76,96),questions=fresh.flatMap(b=>b.questions);
 assert.equal(fresh.length,20);
 assert.equal(questions.length,400);
 assert.equal(questions.filter(q=>q.difficulty==="medium").length,280);
 assert.equal(questions.filter(q=>q.difficulty==="easy").length,120);
 for(const batch of fresh){
  assert.ok(new Set(batch.questions.map(q=>q.correct_answer)).size>1);
  for(const q of batch.questions){
   assert.equal(q.correct_answer,referenceAnswer(q),q.id);
   assert.equal(q.estimated_minutes,q.difficulty==="medium"?5:3);
   assert.equal(q.candidate_binding.estimated_minutes,q.estimated_minutes);
   assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
   assert.deepEqual(q.companies,[]);
  }
 }
});


test("batch 33 expands underrepresented domains without merging numeric variants into evidence",()=>{
 const fresh=generate().slice(96,136),questions=fresh.flatMap(b=>b.questions);
 assert.equal(fresh.length,40);
 assert.equal(questions.length,800);
 assert.equal(questions.filter(q=>q.topic==="dsa").length,480);
 assert.equal(questions.filter(q=>q.topic==="pseudocode").length,200);
 assert.equal(questions.filter(q=>q.topic==="aptitude").length,120);
 for(const batch of fresh){
  assert.equal(batch.questions.length,20);
  assert.ok(new Set(batch.questions.map(q=>q.correct_answer)).size>1);
  for(const q of batch.questions){
   assert.equal(q.family,batch.family);
   assert.equal(q.options[q.correct_index],q.correct_answer);
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
   assert.deepEqual(q.companies,[]);
   assert.ok(!("cognitive_mapping" in q));
   const v=q.proposed_practice_visuals;
   for(const frame of [v.neutral,...v.hints,...v.solution.scenarios.flatMap(s=>s.steps.flatMap(t=>[{cells:t.state},{cells:t.next_state}]))]){
    assert.ok(frame.cells.length>=1&&frame.cells.length<=12);
    assert.equal(new Set(frame.cells.map(c=>c.label)).size,frame.cells.length);
    assert.ok(frame.cells.every(c=>c.label.trim()&&c.label.length<=80&&c.value.trim()&&c.value.length<=180));
   }
  }
 }
});

test("batch 6 adds 780 gap-specific candidates without changing prior families",()=>{
 const fresh=generate().slice(136),questions=fresh.flatMap(b=>b.questions);
 assert.equal(fresh.length,39);
 assert.equal(questions.length,780);
 assert.equal(questions.filter(q=>q.topic==="dsa").length,640);
 assert.equal(questions.filter(q=>q.topic==="pseudocode").length,140);
 for(const b of fresh){
  assert.equal(b.questions.length,20);
  assert.ok(new Set(b.questions.map(q=>q.correct_answer)).size>1);
  for(const q of b.questions){
   assert.equal(q.family,b.family);
   assert.equal(q.options[q.correct_index],q.correct_answer);
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
   assert.equal(q.trust_status,"UNVERIFIED");
   assert.equal(q.serving_status,"UNPUBLISHED");
   assert.deepEqual(q.companies,[]);
   const v=q.proposed_practice_visuals;
   for(const f of [v.neutral,...v.hints,...v.solution.scenarios.flatMap(s=>s.steps.flatMap(t=>[{cells:t.state},{cells:t.next_state}]))]){
    assert.ok(f.cells.length>=1&&f.cells.length<=12);
    assert.equal(new Set(f.cells.map(c=>c.label)).size,f.cells.length);
    assert.ok(f.cells.every(c=>c.label.trim()&&c.label.length<=80&&c.value.trim()&&c.value.length<=180));
   }
  }
 }
});


test("Batch 7 quantitative gap families retain independent answer checks and private review-only state",()=>{
 const newBatches=generate().slice(175,179);
 assert.equal(newBatches.length,4);
 assert.equal(newBatches.flatMap(b=>b.questions).length,80);
 assert.equal(new Set(newBatches.map(b=>b.family)).size,4);
 for(const batch of newBatches){
  assert.equal(batch.release_status,"UNVERIFIED_UNPUBLISHED");
  assert.equal(batch.questions.length,20);
  for(const q of batch.questions){
   assert.equal(q.topic,"aptitude");
   assert.equal(q.trust_status,"UNVERIFIED");
   assert.equal(q.serving_status,"UNPUBLISHED");
   assert.deepEqual(q.companies,[]);
   assert.equal(q.correct_answer,q.options[q.correct_index]);
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.ok(q.proposed_practice_visuals.solution.scenarios.length===2);
   assert.ok(!("practice_visuals" in q));
  }
 }
});


test("Batch 7 pseudocode gap families remain deterministic and quarantined",()=>{
 const batches=generate().slice(179);
 assert.equal(batches.length,7);
 assert.equal(batches.flatMap(b=>b.questions).length,140);
 assert.equal(new Set(batches.map(b=>b.family)).size,7);
 for(const batch of batches){
  assert.equal(batch.release_status,"UNVERIFIED_UNPUBLISHED");
  assert.equal(batch.questions.length,20);
  for(const q of batch.questions){
   assert.equal(q.topic,"pseudocode");
   assert.equal(q.trust_status,"UNVERIFIED");
   assert.equal(q.serving_status,"UNPUBLISHED");
   assert.deepEqual(q.companies,[]);
   assert.equal(q.correct_answer,q.options[q.correct_index]);
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.ok(["pseudocode.state_tracing","pseudocode.boundary_termination","pseudocode.accumulator_patterns","pseudocode.dry_run_techniques","pseudocode.algorithm_correctness","pseudocode.nested_loops"].includes(q.skill_id));
   assert.equal(q.proposed_practice_visuals.solution.scenarios.length,2);
   assert.ok(!("practice_visuals" in q));
  }
 }
});
