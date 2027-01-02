import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {sqlGroupCountExperiments,sqlGroupCountLessonId,sqlGroupCountProfile,sqlGroupTotalLessonId,sqlGroupTotalProfile,sqlGroupAverageLessonId,sqlGroupAverageProfile,sqlWhereBeforeGroupLessonId,sqlWhereBeforeGroupProfile} from "./sqlGroupCountExperiment";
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
    expect(Object.keys(sqlGroupCountExperiments)).toEqual([sqlGroupCountLessonId,sqlGroupTotalLessonId,sqlGroupAverageLessonId,sqlWhereBeforeGroupLessonId]);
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

  it("keeps the count profile restricted to count semantics",()=>{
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


describe("source-bound grouped SUM/HAVING capability",()=>{
  it("binds the exact total-filter source to the grouped SQL teaching model",()=>{
    expect(sqlGroupTotalLessonId).toBe("kinetic.sql.extension.043.v3");
    expect(sqlGroupTotalProfile.engine).toBe("sqlGroup");
    expect(sqlGroupCountExperiments[sqlGroupTotalLessonId]).toBe(sqlGroupTotalProfile);
    expect(validateTeachingCapability(sqlGroupTotalProfile,engineNames)).toEqual([]);
  });

  it("filters by strict total and preserves count and sum in the trace",()=>{
    const result=runLab("sqlGroup",{
      rows:"1:650,1:500,2:1000,2:100,3:400",
      sumThreshold:"1000",
    });
    expect(result.result).toEqual([[1,2,1150],[2,2,1100]]);
    expect(result.frames.at(-1).detail).toContain("sum greater than 1000");
    expect(result.frames.at(-1).rows).toEqual([[1,2,1150],[2,2,1100]]);
  });

  it.each([
    ["1:600,1:400,2:900",1000],
    ["1:-5,1:2,2:0,2:1,3:5",0],
    ["4:700,4:500,5:1200",1000],
  ])("matches an independent SUM/HAVING oracle for %s over %s",(rows,threshold)=>{
    const groups=rows.split(",").reduce((values,part)=>{
      const [rawId,rawAmount]=part.split(":");
      const id=Number(rawId),amount=Number(rawAmount),current=values.get(id)??{count:0,sum:0};
      values.set(id,{count:current.count+1,sum:current.sum+amount});
      return values;
    },new Map<number,{count:number;sum:number}>());
    const oracle=[...groups]
      .filter(([,aggregate])=>aggregate.sum>Number(threshold))
      .map(([id,aggregate])=>[id,aggregate.count,aggregate.sum]);
    expect(runLab("sqlGroup",{rows,sumThreshold:String(threshold)}).result).toEqual(oracle);
  });
});


describe("source-bound WHERE-before-GROUP-BY capability",()=>{
  it("binds the exact row-filter source to the existing grouped SQL model",()=>{
    expect(sqlWhereBeforeGroupLessonId).toBe("kinetic.sql.extension.045.v3");
    expect(sqlWhereBeforeGroupProfile.engine).toBe("sqlGroup");
    expect(sqlGroupCountExperiments[sqlWhereBeforeGroupLessonId]).toBe(sqlWhereBeforeGroupProfile);
    expect(validateTeachingCapability(sqlWhereBeforeGroupProfile,engineNames)).toEqual([]);
  });

  it("filters unpaid orders before grouping customer counts and totals",()=>{
    const result=runLab("sqlGroup",{
      rows:"1:40:paid,1:25:unpaid,1:60:paid,2:30:unpaid,2:70:paid",
      whereStatus:"paid",
    });
    expect(result.frames[0].title).toBe("WHERE");
    expect(result.frames[0].rows).toEqual([
      [1,40,"paid","keep"],
      [1,25,"unpaid","filter out"],
      [1,60,"paid","keep"],
      [2,30,"unpaid","filter out"],
      [2,70,"paid","keep"],
    ]);
    expect(result.result).toEqual([[1,2,100],[2,1,70]]);
    expect(result.frames.at(-1).detail).toContain("no HAVING filter");
  });

  it("applies WHERE before a separate HAVING sum condition",()=>{
    const result=runLab("sqlGroup",{
      rows:"1:40:paid,1:25:unpaid,1:60:paid,2:30:unpaid,2:70:paid",
      whereStatus:"paid",
      sumThreshold:"80",
    });
    expect(result.result).toEqual([[1,2,100]]);
    expect(result.frames[0].title).toBe("WHERE");
    expect(result.frames.at(-1).title).toBe("HAVING");
  });

  it.each([
    ["1:10:paid,1:20:unpaid,2:30:paid","paid"],
    ["1:5:unpaid,1:8:unpaid,2:1:paid","unpaid"],
  ])("matches an independent pre-group filter oracle for %s where status is %s",(rows,status)=>{
    const groups=rows.split(",").reduce((values,part)=>{
      const [rawId,rawAmount,rowStatus]=part.split(":");
      if(rowStatus!==status)return values;
      const id=Number(rawId),amount=Number(rawAmount),current=values.get(id)??{count:0,sum:0};
      values.set(id,{count:current.count+1,sum:current.sum+amount});
      return values;
    },new Map<number,{count:number;sum:number}>());
    const oracle=[...groups].map(([id,aggregate])=>[id,aggregate.count,aggregate.sum]);
    expect(runLab("sqlGroup",{rows,whereStatus:status}).result).toEqual(oracle);
  });

  it("rejects malformed status rows and unsupported WHERE values",()=>{
    expect(()=>runLab("sqlGroup",{rows:"1:10:done",whereStatus:"paid"})).toThrow("Each row status must be paid or unpaid.");
    expect(()=>runLab("sqlGroup",{rows:"1:10:paid",whereStatus:"pending"})).toThrow("Choose paid or unpaid for the WHERE status.");
  });
});
