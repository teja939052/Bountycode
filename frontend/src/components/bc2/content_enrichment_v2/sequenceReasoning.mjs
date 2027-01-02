// Explicit-rule formative sequence traces. A finite prefix never establishes
// an unrestricted unique continuation; validate only the selected rule.
function terms(raw,min) {
  if(typeof raw!=='string')throw Error('Enter comma-separated whole terms.');
  const entries=raw.split(',');
  if(entries.length<min||entries.length>12)throw Error(`Enter ${min}–12 whole terms.`);
  return entries.map(s=>{
    if(!/^[+-]?\d+$/.test(s.trim()))throw Error('Every term must be a whole number.');
    const n=Number(s);
    if(!Number.isSafeInteger(n)||Math.abs(n)>1000000)throw Error('Every term must lie between −1000000 and 1000000.');
    return n;
  });
}
const diffs=values=>values.slice(1).map((x,i)=>x-values[i]);
const constant=values=>values.every(n=>n===values[0]);
const visual=(label,values,changed=[])=>({kind:'indexed_array',label,items:values.map(String),changed});
function secondDifferences(input) {
 const values=terms(input.values,4);
 const first=diffs(values),second=diffs(first);
 const valid=constant(second);
 const nextDiff=first.at(-1)+second[0],next=values.at(-1)+nextDiff;
 const frames=[
  {title:'Inspect neighbouring terms',detail:'The model tests the explicit constant-second-difference rule, not every possible pattern.',cells:[],visual:visual('Given terms',values)},
  {title:'Compute first differences',detail:'Subtract the previous term from each following term; keep direction and sign.',cells:[],
   headers:['Transition','Previous term','Next term','Difference'],rows:first.map((d,i)=>[`${i+1} → ${i+2}`,values[i],values[i+1],d]),rowIds:first.map((_,i)=>String(i))},
  {title:'Test the change in differences',detail:valid?`All second differences equal ${second[0]}.`:'The second differences are not constant. One mismatching change invalidates this particular rule.',cells:[],
   headers:['Difference transition','Previous difference','Next difference','Second difference'],rows:second.map((d,i)=>[`${i+1} → ${i+2}`,first[i],first[i+1],d]),rowIds:second.map((_,i)=>String(i)),
   visual:visual('Second differences',second,second.map((d,i)=>d!==second[0]?i:-1).filter(i=>i>=0))},
  valid?{title:'Extend the validated rule',detail:`Last difference ${first.at(-1)} + constant change ${second[0]} = ${nextDiff}; last term ${values.at(-1)} + ${nextDiff} = ${next}. This continuation is conditional on the selected rule.`,cells:[],
   visual:visual('Extended terms',[...values,next],[values.length])}:
   {title:'Reject this continuation rule',detail:'Do not force another term under a violated rule. Investigate a different justified model.',cells:[],visual:visual('Unchanged prefix',values)},
 ];
 return {frames,result:valid?next:'Rule fails'};
}
function interleaved(input) {
 const values=terms(input.values,6);
 const odd=values.filter((_,i)=>i%2===0),even=values.filter((_,i)=>i%2===1);
 const oddD=diffs(odd),evenD=diffs(even);
 const validOdd=constant(oddD),validEven=constant(evenD),valid=validOdd&&validEven;
 const nextOdd=values.length%2===0,track=nextOdd?odd:even,step=(nextOdd?oddD:evenD)[0],next=track.at(-1)+step;
 const frames=[
  {title:'Identify positions before looking for a rule',detail:'Use one-based positions: 1,3,5,… and 2,4,6,… form different tracks.',cells:[],visual:visual('Given terms',values)},
  {title:'Separate the odd and even tracks',detail:'Keep each track in its original order. A gap between adjacent original terms need not be a track difference.',cells:[],
   headers:['Track','Original positions','Values','Track differences'],rowIds:['odd','even'],
   rows:[['Odd',odd.map((_,i)=>2*i+1).join(', '),odd.join(', '),oddD.join(', ')],['Even',even.map((_,i)=>2*i+2).join(', '),even.join(', '),evenD.join(', ')]]},
  {title:'Check both arithmetic tracks',detail:'Both tracks must have constant differences for this selected two-track rule.',cells:[],
   headers:['Track','Differences','Rule check'],rowIds:['odd','even'],rows:[['Odd',oddD.join(', '),validOdd?'Consistent':'Inconsistent'],['Even',evenD.join(', '),validEven?'Consistent':'Inconsistent']]},
  valid?{title:`Extend the ${nextOdd?'odd':'even'} track`,detail:`Position ${values.length+1} belongs to the ${nextOdd?'odd':'even'} track. Add its difference ${step} to its last value ${track.at(-1)} to obtain ${next}. This is conditional on the selected rule.`,cells:[],
   visual:visual('Extended terms',[...values,next],[values.length])}:
   {title:'Reject the two-track rule',detail:'At least one track is inconsistent. Do not extrapolate only the track containing the next position.',cells:[],visual:visual('Unchanged prefix',values)},
 ];
 return {frames,result:valid?next:'Rule fails'};
}
export const sequenceReasoningModels={constantSecondDifferences:secondDifferences,interleavedArithmetic:interleaved};
