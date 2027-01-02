// Controlled, source-bound verbal teaching traces. These are formative
// explanations of fixed examples and contrasts, never a free-text grader.
const readingCases={
 pilot:{
  spans:['In a 20-person pilot, average completion time fell from 12 to 10 minutes.','The author recommends another trial before rollout.'],
  claims:[
   {text:'The average time fell from 12 to 10 minutes in this pilot.',kind:'evidence',spans:[0],why:'This reports the measured change in the named sample, not a universal result.'},
   {text:'The author recommends another trial before rollout.',kind:'recommendation',spans:[1],why:'This states an action the author recommends, rather than a measured outcome.'},
   {text:'Every future participant will finish in 10 minutes.',kind:'unsupported',spans:[0],why:'A sample average is not an individual time or a guarantee about everyone.'},
   {text:'The pilot proves the change caused the reduction.',kind:'unsupported',spans:[0],why:'The passage reports a reduction, but supplies no controlled comparison or established cause.'},
  ],
 },
 explicit:{
  spans:['Lab closes at five.'],
  claims:[
   {text:'It closes at five.',kind:'stated',spans:[0],why:'The pronoun refers to the lab, and the time is explicitly stated.'},
   {text:'On the same clock cycle, the closing time is one hour before six.',kind:'inferred',spans:[0],why:'Compare the stated time five with six on the same clock cycle. The one-hour interval is derived, not directly stated.'},
   {text:'The lab opens at nine.',kind:'unsupported',spans:[],why:'No opening time is provided. Do not fill missing information from routine expectations.'},
  ],
 },
 central:{
  spans:['Trees cool streets.','Shade reduces heat and leaves release water.'],
  claims:[
   {text:'Trees cool streets.',kind:'central claim',spans:[0,1],why:'The first sentence expresses the general point; the next sentence supplies mechanisms supporting it.'},
   {text:'Shade reduces heat.',kind:'supporting detail',spans:[1],why:'This offers one mechanism that supports the broader cooling claim.'},
   {text:'Leaves release water.',kind:'supporting detail',spans:[1],why:'This is another supporting mechanism, not the whole passage’s point.'},
   {text:'Only shade can cool streets.',kind:'unsupported',spans:[1],why:'The passage gives two mechanisms and does not establish exclusivity.'},
  ],
 },
 qualifier:{
  spans:['Some students prefer online lessons.'],
  claims:[
   {text:'At least one student prefers them.',kind:'entailed',spans:[0],why:'Some establishes at least one, without establishing how many.'},
   {text:'All students prefer them.',kind:'not established',spans:[0],why:'Some may be compatible with all; the statement does not prove all.'},
   {text:'No student prefers them.',kind:'contradicted',spans:[0],why:'No means zero, which conflicts with at least one.'},
   {text:'Most students prefer them.',kind:'not established',spans:[0],why:'Some does not establish a majority.'},
  ],
 },
};
function readingCase(spec,input){
 const choice=typeof input.claim==='string'&&/^[A-D]$/.test(input.claim)?input.claim.charCodeAt(0)-65:-1;
 if(choice<0||choice>=spec.claims.length)throw Error(`Choose a claim from A through ${String.fromCharCode(64+spec.claims.length)}.`);
 const claim=spec.claims[choice];
 const slot=String.fromCharCode(65+choice);
 return {frames:[
  {title:'Read the passage and the selected claim',detail:'Decide what the passage actually establishes before classifying the claim.',stage:'read',
   cells:[{label:'Selected claim',value:claim.text,active:true}],
   headers:['Span','Passage text'],rows:spec.spans.map((s,i)=>[`S${i+1}`,s]),rowIds:spec.spans.map((_,i)=>`s${i+1}`)},
  {title:'Locate the relevant evidence',detail:claim.spans.length?'The marked spans are relevant to testing the claim; relevance by itself does not prove the claim.':'No span states or establishes this fact.',
   cells:[{label:`Claim ${slot}`,value:claim.text}],
   headers:['Span','Passage text','Evidence role'],rows:spec.spans.map((s,i)=>[`S${i+1}`,s,claim.spans.includes(i)?'Relevant to claim':'Not needed for this claim']),rowIds:spec.spans.map((_,i)=>`s${i+1}`),stage:'evidence'},
  {title:'Classify the claim without overstating it',detail:claim.why,cells:[{label:'Classification',value:claim.kind,active:true},{label:'Claim',value:claim.text}],stage:'conclusion'},
 ],result:claim.kind};
}
const paragraphs={
 prototype:{sentences:['A team built a prototype.','It failed under heavy traffic.','Therefore, the team added caching.'],dependencies:[[0,1,'Introduce the prototype before the pronoun “It”.'],[1,2,'The failure must precede the response introduced by “Therefore”.']]},
 server:{sentences:['A new server arrived.','It was installed.'],dependencies:[[0,1,'Introduce the server before referring to it as “It”.']]},
 temporal:{sentences:['Team drafted a plan.','Then it reviewed the plan.'],dependencies:[[0,1,'“Then” marks review after drafting; “the plan” refers to the introduced plan.']]},
 example:{sentences:['Caches avoid repeated work.','For example, a browser stores images.'],dependencies:[[0,1,'“For example” introduces an illustration of the general claim.']]},
};
function paragraph(spec,input){
 const names=spec.sentences.map((_,i)=>String.fromCharCode(65+i));
 if(typeof input.order!=='string')throw Error('Enter the sentence labels in reading order.');
 const order=input.order.split(',').map(v=>v.trim());
 if(order.length!==names.length||new Set(order).size!==names.length||order.some(v=>!names.includes(v)))throw Error(`Use every label ${names.join(', ')} exactly once.`);
 const positions=Object.fromEntries(order.map((id,index)=>[id,index]));
 const checks=spec.dependencies.map(([a,b,why])=>({a:names[a],b:names[b],why,valid:positions[names[a]]<positions[names[b]]}));
 const violations=checks.filter(c=>!c.valid).length;
 return {frames:[
  {title:'Read your proposed paragraph',detail:'Keep the sentences unchanged. Test the reference and transition dependencies in the proposed order.',cells:[],
   headers:['Position','Label','Sentence'],rows:order.map((id,i)=>[i+1,id,spec.sentences[names.indexOf(id)]]),rowIds:order,stage:'sequence'},
  {title:'Check reference and transition constraints',detail:'Each dependency requires its first sentence to appear before the second. Passing one dependency does not excuse another failure.',cells:[],
   headers:['Dependency','Evidence','Check'],rows:checks.map(c=>[`${c.a} before ${c.b}`,c.why,c.valid?'Kept':'Broken']),rowIds:checks.map(c=>c.a+c.b),stage:'constraints'},
  {title:'Compare against the coherent source order',detail:violations===0?'All declared dependencies are satisfied in this controlled source example.':`${violations} declared dependency/dependencies are broken. Inspect the missing introduction, transition or causal connection before reordering.`,
   headers:['Proposed sequence','Source-coherent sequence'],rows:order.map((id,i)=>[`${id}: ${spec.sentences[names.indexOf(id)]}`,`${names[i]}: ${spec.sentences[i]}`]),rowIds:order,
   cells:[{label:'Broken dependencies',value:String(violations),active:true}],stage:'comparison'},
 ],result:violations};
}
const updateParts={
 status:['Staging checkout is failing.','The release is ready.','Something went wrong.'],
 cause:['Investigation is ongoing.','The database caused it.','The cause is definitely fixed.'],
 next:['Next update at 4 PM.','More news eventually.','No further update is planned.'],
};
function uncertainty(input){
 const keys=['status','cause','next'];
 const selection=keys.map(key=>{
  const value=input[key];
  if(typeof value!=='string'||! /^[ABC]$/.test(value))throw Error(`Choose A, B or C for ${key}.`);
  return value.charCodeAt(0)-65;
 });
 const messages=keys.map((key,index)=>updateParts[key][selection[index]]);
 const issues=[
  ['Confirmed issue',selection[0]===0,selection[0]===0?'Names the observed failure and environment.':selection[0]===1?'Readiness is not established by a failing staging test.':'Does not identify the affected checkout or environment.'],
  ['Unknown cause',selection[1]===0,selection[1]===0?'Preserves uncertainty while investigation is ongoing.':'Makes an unsupported claim about cause or resolution.'],
  ['Actionable timing',selection[2]===0,selection[2]===0?'Names a specific next update time, not a promise of resolution.':'Does not provide a specific next update time.'],
 ];
 const missing=issues.filter(i=>!i[1]).length;
 return {frames:[
  {title:'Identify what is known and unknown',detail:'A release test fails only in staging; root cause is not yet known. The source scenario does not establish the impact outside staging.',
   cells:[{label:'Confirmed',value:'Staging checkout failure'},{label:'Unknown',value:'Root cause and resolution'}],stage:'scenario'},
  {title:'Inspect the proposed update',detail:messages.join(' '),cells:[],headers:['Part','Proposed text'],rows:keys.map((_,i)=>[issues[i][0],messages[i]]),rowIds:keys,stage:'compose'},
  {title:'Check the three declared communication criteria',detail:'This is a controlled teaching rubric for this source situation, not a general writing score.',
   headers:['Criterion','Check','Reason'],rows:issues.map(([name,ok,reason])=>[name,ok?'Met':'Needs revision',reason]),rowIds:keys,
   cells:[{label:'Criteria needing revision',value:String(missing),active:true}],stage:'compare'},
 ],result:missing};
}
export const verbalEvidenceModels={
 pilotClaimEvidence:input=>readingCase(readingCases.pilot,input),
 explicitClaimEvidence:input=>readingCase(readingCases.explicit,input),
 centralClaimEvidence:input=>readingCase(readingCases.central,input),
 qualifierClaimEvidence:input=>readingCase(readingCases.qualifier,input),
 prototypeParagraphOrder:input=>paragraph(paragraphs.prototype,input),
 serverParagraphOrder:input=>paragraph(paragraphs.server,input),
 temporalParagraphOrder:input=>paragraph(paragraphs.temporal,input),
 exampleParagraphOrder:input=>paragraph(paragraphs.example,input),
 uncertaintyUpdate:uncertainty,
};
