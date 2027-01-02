import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {sqlGroupCountExperiments,sqlGroupCountLessonId,sqlGroupCountProfile,sqlGroupTotalLessonId,sqlGroupTotalProfile} from "./sqlGroupCountExperiment";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";

function initial(){return Object.fromEntries(sqlGroupCountProfile.fields.map(field=>[field.key,field.initial]))}

function oracle(rows:string,minCount:number){
  const counts=new Map<number,{count:number;sum:number}>();
  for(const part of rows.split(",")){
    const [rawGroup,raw]=part.split(":");
    const group=Number(rawGroup);
    const value=Number(raw),current=counts.get(group)??{count:0,sum:0};
    counts.set(group,{count:current.count+1,sum:current.sum+value});
  }
  return [...counts].filter(([,v])=>v.count>=minCount).map(([group,v])=>[Number(group),v.count,v.sum]);
}

describe("source-bound grouped COUNT/HAVING capability",()=>{
  it("keeps count and total bindings on their exact lesson IDs",()=>{
    expect(Object.keys(sqlGroupCountExperiments)).toEqual([sqlGroupCountLessonId,sqlGroupTotalLessonId]);
    expect(sqlGroupCountLessonId).toBe("kinetic.sql.extension.042.v3");
    expect(sqlGroupCountProfile.engine).toBe("sqlGroup");
    expect(validateTeachingCapability(sqlGroupCountProfile,engineNames)).toEqual([]);
  });

  it("projects count and sum by group before the HAVING count filter",()=>{
    const result=runLab("sqlGroup",initial());
    expect(result.result).toEqual([[3,3,28]]);
    expect(result.frames.at(-1).title).toBe("HAVING");
    expect(result.frames.at(-1).rows).toEqual([[3,3,28]]);
    expect(result.frames.at(-1).detail).toContain("count at least 3");
  });

  it.each([
    ["1:10,1:20,2:12",1],
    ["1:10,1:20,2:12",2],
    ["1:-2,1:4,2:9,2:1,3:0",3],
    ["5:5,6:5,7:5",1],
  ])("matches independent grouped-count oracle for %s with threshold %s",(rows,minCount)=>{
    const result=runLab("sqlGroup",{rows,minCount:String(minCount)});
    expect(result.result).toEqual(oracle(rows,Number(minCount)));
  });

  it("does not claim group-total or group-average filtering",()=>{
    expect(sqlGroupCountProfile.fields.map(field=>field.key)).toEqual(["rows","minCount"]);
    expect(()=>runLab("sqlGroup",{...initial(),minCount:"0"})).toThrow();
  });
});
