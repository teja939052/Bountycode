import {describe,expect,it} from "vitest";
import {boundaryCasesForLesson,pairCase,scannerCase} from "./boundaryCases";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
const state=(f:ReturnType<typeof scannerCase>["trace"][number],label:string)=>f.state.find(c=>c.label===label)?.value;

describe("Golden boundary cases",()=>{
 it("binds the actual authored lesson identities and never guesses by skill/title",()=>{
  expect(boundaryCasesForLesson("java-l02-07")).toEqual(boundaryCasesForLesson("kinetic.java.application.07.v2"));
  expect(boundaryCasesForLesson("kinetic.beginner.loops.19.v1")?.cases).toHaveLength(5);
  expect(boundaryCasesForLesson("Scanner")).toBeUndefined();
  expect(boundaryCasesForLesson("coding.input_output")).toBeUndefined();
 });
 it("distinguishes the unread label from an empty returned value, including CRLF",()=>{
  for(const sep of ["\n","\r\n"]) for(const name of ["Ada Rao","","  Ada Rao  "]) for(const repair of [false,true]){
   const example=scannerCase("case",12,name,repair,sep);
   const read=example.trace.find(f=>f.title==="Read label")!;
   expect(state(read,"Cursor")).toBe(String(repair?example.stdin!.length:2+sep.length));
   expect(state(read,"Unread")).toBe(JSON.stringify(repair?"":name+sep));
   expect(state(read,"label")).toBe(JSON.stringify(repair?name:""));
   expect(example.code.split("\n")[read.line-1]).toContain("String label = in.nextLine()");
   expect(example.illustrative_output).toBe("12:["+ (repair?name:"")+"]\n");
  }
 });
 it("enumerates exact pair sets, including missing final-index pairs and empty ranges",()=>{
  for(let n=0;n<=6;n++)for(const broken of [false,true]){
   const example=pairCase("case",n,broken);
   const expected:string[]=[],missing:string[]=[];
   for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
    (broken&&j===n-1?missing:expected).push("("+i+","+j+")");
   }
   const visits=example.trace.filter(f=>f.title.startsWith("Visit ")).map(f=>f.title.slice(6));
   expect(visits).toEqual(expected);expect(new Set(visits).size).toBe(visits.length);
   const final=example.trace.at(-1)!;
   expect(state(final,"Missing")).toBe(missing.join(" ")||"—");
   expect(state(final,"Visited")).toBe(expected.join(" ")||"—");
   expect(example.illustrative_output).toBe(expected.length+"\n");
   for(const f of example.trace)expect(example.code.split("\n")[f.line-1]).toBeTruthy();
  }
 });
 it.skipIf(process.env.BOUNTY_JAVA_PARITY!=="1")("matches a real local Java runtime on every authored variant",()=>{
  const dir=mkdtempSync(join(tmpdir(),"bounty-boundaries-"));
  try{
   const file=join(dir,"Main.java");
   for(const slug of ["java-l02-07","kinetic.beginner.loops.19.v1"]){
    for(const c of boundaryCasesForLesson(slug)!.cases){
     writeFileSync(file,c.code);
     const result=spawnSync("java",[file],{input:c.stdin??"",encoding:"utf8",timeout:15000});
     expect(result.status,c.label+": "+result.stderr).toBe(0);
     expect(result.stdout.replace(/\r\n/g,"\n"),c.label).toBe(c.illustrative_output);
    }
   }
  }finally{rmSync(dir,{recursive:true,force:true});}
 },60000);
});
