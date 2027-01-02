import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {sqlGroupCountExperiments,sqlGroupCountLessonId,sqlGroupCountProfile,sqlGroupTotalLessonId,sqlGroupTotalProfile,sqlGroupAverageLessonId,sqlGroupAverageProfile} from "./sqlGroupCountExperiment";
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
    expect(Object.keys(sqlGroupCountExperiments)).toEqual([sqlGroupCountLessonId,sqlGroupTotalLessonId,sqlGroupAverageLessonId]);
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


describe("source-bound grouped AVG/HAVING capability",()=>{
  it("binds the exact average-filter source to the grouped SQL teaching model",()=>{
    expect(sqlGroupAverageLessonId).toBe("kinetic.sql.extension.044.v3");
    expect(sqlGroupAverageProfile.engine).toBe("sqlGroup");
    expect(sqlGroupCountExperiments[sqlGroupAverageLessonId]).toBe(sqlGroupAverageProfile);
    expect(validateTeachingCapability(sqlGroupAverageProfile,engineNames)).toEqual([]);
  });

  it("shows per-group averages and includes a group exactly at the threshold",()=>{
    const result=runLab("sqlGroup",{
      rows:"1:70,1:50,2:59,2:59,3:60",
      avgThreshold:"60",
    });
    expect(result.result).toEqual([[1,2,120,60],[3,1,60,60]]);
    expect(result.frames.at(-1).detail).toContain("average at least 60");
    expect(result.frames.at(-1).headers).toEqual(["Group","Count","Sum","Average"]);
  });

  it.each([
    ["1:70,1:50,2:59,2:59,3:60",60],
    ["1:-2,1:1,2:4,2:6,3:0",2.5],
    ["4:7,4:8,5:10",7.5],
  ])("matches an independent AVG/HAVING oracle for %s at %s",(rows,threshold)=>{
    const expected=rows.split(",").reduce((groups,part)=>{
      const [rawId,rawScore]=part.split(":");
      const id=Number(rawId),score=Number(rawScore),current=groups.get(id)??{count:0,sum:0};
      groups.set(id,{count:current.count+1,sum:current.sum+score});
      return groups;
    },new Map<number,{count:number;sum:number}>());
    const oracle=[...expected]
      .filter(([,aggregate])=>aggregate.sum/aggregate.count>=Number(threshold))
      .map(([id,aggregate])=>[id,aggregate.count,aggregate.sum,aggregate.sum/aggregate.count]);
    expect(runLab("sqlGroup",{rows,avgThreshold:String(threshold)}).result).toEqual(oracle);
  });

  it("rejects selecting SUM and AVG filters at the same time",()=>{
    expect(()=>runLab("sqlGroup",{rows:"1:2",sumThreshold:"1",avgThreshold:"1"})).toThrow("Choose one aggregate filter.");
  });
});
