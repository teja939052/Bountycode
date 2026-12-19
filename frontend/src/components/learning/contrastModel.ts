import {matchesLearningBinding} from "./learningBindingIdentity";
import type {TeachingCase} from "./TeachingCaseLab";

export const normalizeContrastOutput=(value:string)=>value.replace(/\r\n/g,"\n").replace(/\r/g,"\n").replace(/\n$/,"");
export function validContrastPair(cases:TeachingCase[]):boolean{
 return cases.length>=2&&cases.slice(0,2).every(c=>typeof c.label==="string"&&!!c.label.trim()&&typeof c.code==="string"&&!!c.code.trim()&&typeof c.illustrative_output==="string"&&typeof c.reasoning==="string"&&!!c.reasoning.trim())&&cases[0].label!==cases[1].label&&cases[0].code!==cases[1].code;
}
export type ContrastLine={a:string|null;b:string|null;changed:boolean;lineA:number|null;lineB:number|null};
/** Longest common subsequence aligns insertions/deletions rather than shifting every later line. Bounded work on authored examples. */
export function alignContrastLines(a:string,b:string):ContrastLine[]{
 const left=a.replace(/\r\n/g,"\n").split("\n"),right=b.replace(/\r\n/g,"\n").split("\n");
 if(left.length*right.length>40000)return [];
 const dp=Array.from({length:left.length+1},()=>new Uint16Array(right.length+1));
 for(let i=left.length-1;i>=0;i--)for(let j=right.length-1;j>=0;j--)dp[i][j]=left[i]===right[j]?1+dp[i+1][j+1]:Math.max(dp[i+1][j],dp[i][j+1]);
 const out:ContrastLine[]=[];let i=0,j=0;
 while(i<left.length||j<right.length){
  if(i<left.length&&j<right.length&&left[i]===right[j]){out.push({a:left[i],b:right[j],changed:false,lineA:i+1,lineB:j+1});i++;j++}
  else if(j>=right.length||(i<left.length&&dp[i+1][j]>=dp[i][j+1])){out.push({a:left[i],b:null,changed:true,lineA:i+1,lineB:null});i++}
  else {out.push({a:null,b:right[j],changed:true,lineA:null,lineB:j+1});j++}
 }
 return out;
}
export type Prediction={text:string;noOutput:boolean};
export function comparePredictions(cases:[TeachingCase,TeachingCase],answers:[Prediction,Prediction]){
 const expected=cases.map(c=>normalizeContrastOutput(c.illustrative_output));
 const supplied=answers.map(a=>a.noOutput?"":normalizeContrastOutput(a.text));
 const correct=expected.map((x,i)=>x===supplied[i]);
 const feedback=correct.every(Boolean)?"Both predictions match.":expected[0]!==expected[1]&&supplied[0]===expected[1]&&supplied[1]===expected[0]?"The two outputs appear swapped. Check which code belongs to each case.":expected[0]!==expected[1]&&supplied[0]===supplied[1]?"You predicted identical outputs, but the authored cases differ. Revisit the changed operation.":"Compare each prediction with its own case and explanation.";
 return {correct,feedback};
}

// Match authored content version and skill; never enable on assessment phase.
export function contrastAllowed(enabled:boolean,phase:string,lesson:{version?:string;skill_id?:string},binding:{version:string;skillId:string}|undefined):boolean{
 return enabled&&phase==="learn"&&matchesLearningBinding(lesson,binding);
}
