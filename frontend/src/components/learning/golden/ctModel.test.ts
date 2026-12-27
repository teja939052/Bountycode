import {describe,expect,it} from "vitest";
import {CT_CONCEPTS,initialControls,matchingConcepts} from "./ctModel";

function permutations<T>(items:T[]):T[][]{
 if(items.length===0)return [[]];
 return items.flatMap((v,i)=>permutations(items.filter((_,j)=>j!==i)).map(rest=>[v,...rest]));
}

describe("golden CT formative models",()=>{
 it("has ten unique concepts with exact canonical lesson and skill matching",()=>{
  expect(CT_CONCEPTS).toHaveLength(10);
  expect(new Set(CT_CONCEPTS.map(c=>c.id)).size).toBe(10);
  for(const c of CT_CONCEPTS){
   expect(matchingConcepts(c.skill,c.lesson)).toContain(c);
   expect(matchingConcepts("unrelated",c.lesson)).toEqual([]);
  }
 });

 it("maps explicitly reviewed runtime IDs and refuses unrelated lessons",()=>{
  expect(matchingConcepts("ct.abstraction","ct-l01-01").map(c=>c.id)).toEqual(["GL-001-003"]);
  expect(matchingConcepts("ct.problem_decomposition","ct-l02-01").map(c=>c.id)).toEqual(["GL-001-001"]);
  expect(matchingConcepts("ct.sequential_execution","ct-l08-03").map(c=>c.id)).toEqual(["GL-001-005","GL-001-007"]);
  expect(matchingConcepts("ct.abstraction","ct-l02-01")).toEqual([]);
  expect(matchingConcepts("ct.problem_decomposition","ct-l02-02")).toEqual([]);
 });
 for(const c of CT_CONCEPTS){
  it(c.title+" has deterministic valid frames and answers for all bounded inputs",()=>{
   for(let n=c.input.min;n<=c.input.max;n++){
    for(const alternate of [false,true]){
     for(const order of permutations(c.actions??[])){
      const input={n,alternate,order};
      const a=c.build(input), b=c.build(input);
      expect(a).toEqual(b);
      expect(a.length).toBeGreaterThan(1);
      for(const f of a){
       const ids=new Set(f.nodes.map(v=>v.id));
       expect(ids.size).toBe(f.nodes.length);
       expect(ids.has(f.active)).toBe(true);
       if(f.from)expect(ids.has(f.from)).toBe(true);
       for(const [x,y] of f.edges){expect(ids.has(x)).toBe(true);expect(ids.has(y)).toBe(true);}
       expect(f.explanation.length).toBeGreaterThan(10);
      }
      const q=c.predict(input);
      expect(q.options).toContain(q.correct);
     }
    }
   }
  });
 }
 it("blocks pickup before dependencies or after rejected payment",()=>{
  const c=CT_CONCEPTS[0],a=initialControls(c);
  expect(c.predict(a).correct).toBe("Yes");
  expect(c.predict({...a,alternate:true}).correct).toBe("No");
  const early={...a,order:["Collect","Pay","Prepare"]};
  expect(c.predict(early).correct).toBe("No");
  expect(c.build(early).at(-1)?.nodes.find(v=>v.id==="pick")?.value).toBe("Waiting");
 });
 it("distinguishes zero iterations and early stopping",()=>{
  const c=CT_CONCEPTS[8],a=initialControls(c);
  expect(c.build({...a,n:0})).toHaveLength(2);
  expect(c.predict({...a,n:0}).correct).toBe("0");
  expect(c.predict({...a,n:5,alternate:true}).correct).toBe("4");
 });
 it("demonstrates a boundary difference and an incorrect route",()=>{
  const c=CT_CONCEPTS[7],a=initialControls(c);
  expect(c.predict({...a,n:40}).correct).toBe("Pass");
  expect(c.predict({...a,n:40,alternate:true}).correct).toBe("Fail");
  const d=CT_CONCEPTS[9];
  expect(d.predict({...initialControls(d),n:3,alternate:true}).correct).toBe("(3,-1)");
 });
});
