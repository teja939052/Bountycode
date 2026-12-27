// Operator-only audit: exercise the actual source projections and the same
// browser adapters over every founder-approved reference question.
// Private source data stays inside the local process pipe; print counts only.
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
import {sourceSegments,sourceVisuals,sourceChoice} from "../src/utils/revisionSourceVisuals.mjs";
import {sourceArtifactRun} from "../src/utils/dryRunModel.mjs";
const backend=fileURLToPath(new URL("../../backend/",import.meta.url));
const source=spawnSync(process.env.PYTHON??"python",["-c",`
import json
from app.services.curated_revision import inventory, question, answer
rows, status = inventory()
assert not status["blocked_banks"] and len(rows) == status["approved_source_records"]
for identity in rows:
    q, a = question(identity), answer(identity)
    assert q["version"] == a["version"] and not q["graded"] and not a["graded"]
    print(json.dumps({"id": identity,"domain": q["domain"],"prompt": q["question"],
      "explanation": a["explanation"],"replay": a["source_replay"],
      "options":q["options"],"answer_key":a["answer_key"],"answer_text":a["answer"],
      "source_map": bool(a["reference_analysis"] or a["question_analysis"]),
      "dataset": bool(q["datasets"]), "example": bool(q["examples"]),
      "source_code": bool(q["code"])}))
`],{cwd:backend,encoding:"utf8",maxBuffer:64*1024*1024});
if(source.status!==0)throw Error("Source projection audit failed");
const seen=new Set(),counts={questions:0,explanation_readers:0,multisegment_readers:0,
 structured_literal_questions:0,prompt_literal_questions:0,explanation_literal_questions:0,
 source_option_comparisons:0,authored_replays:0,authored_frames:0,source_maps:0,datasets:0,examples:0,source_code:0,
 distinct_structured_or_source_visual_questions:0,reading_only_questions:0};
const domains={};
for(const line of source.stdout.trim().split("\n")){
 const row=JSON.parse(line);
 assert.ok(!seen.has(row.id));seen.add(row.id);
 const pages=sourceSegments(row.explanation);
 assert.equal(pages.join(""),row.explanation);
 assert.ok(pages.length>0);
 const pre=sourceVisuals(row.prompt),post=pages.flatMap(sourceVisuals);
 for(const [text,models] of [[row.prompt,pre],[row.explanation,post]]){
  for(const model of models){
   assert.ok(text.includes(model.fragment));
   assert.ok(model.cells.every(c=>model.fragment.includes(c.value)));
  }
 }
 const run=sourceArtifactRun(row.replay);
 if(row.replay)assert.ok(run);
 const choice=sourceChoice(row.options,row.answer_key,row.answer_text);
 if(choice)assert.ok(row.options.some(o=>o.id===choice.id));
 counts.source_option_comparisons+=Number(!!choice);
 const literal=!!(pre.length||post.length),structured=!!(literal||choice||run||row.source_map||row.dataset||row.example||row.source_code);
 counts.questions++;counts.explanation_readers++;counts.multisegment_readers+=Number(pages.length>1);
 counts.structured_literal_questions+=Number(literal);counts.prompt_literal_questions+=Number(!!pre.length);counts.explanation_literal_questions+=Number(!!post.length);
 counts.authored_replays+=Number(!!run);counts.authored_frames+=run?.scenarios[0].frames.length??0;
 for(const [key,value] of [["source_maps",row.source_map],["datasets",row.dataset],["examples",row.example],["source_code",row.source_code]])counts[key]+=Number(value);
 counts.distinct_structured_or_source_visual_questions+=Number(structured);counts.reading_only_questions+=Number(!structured);
 const d=domains[row.domain]??={questions:0,structured:0};d.questions++;d.structured+=Number(structured);
}
assert.equal(counts.questions,7210);assert.equal(counts.explanation_readers,counts.questions);
assert.equal(counts.distinct_structured_or_source_visual_questions+counts.reading_only_questions,counts.questions);
console.log(JSON.stringify({status:"PASS",...counts,domains,public_release_authorized:false},null,2));
