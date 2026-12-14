// Deterministic contract extraction report. It never edits source question banks
// and never promotes generated metadata into the trusted publishing pipeline.
import {readFileSync, mkdirSync, writeFileSync} from "node:fs";
import {dirname, resolve} from "node:path";
import {createHash} from "node:crypto";

const source=resolve(process.argv[2]||"backend/app/data/verified_question_bank.json");
const output=resolve(process.argv[3]||"compiler-browser/verification/question-contract-audit.json");
const questions=JSON.parse(readFileSync(source,"utf8"));
const sourceBytes=readFileSync(source);
const sha256=(value)=>createHash("sha256").update(Buffer.isBuffer(value)?value:typeof value==="string"?value:JSON.stringify(value)).digest("hex");
const isInt=(value)=>Number.isInteger(value);
function inferType(value){
  if(typeof value==="boolean")return "bool";
  if(typeof value==="string")return "string";
  if(typeof value==="number")return isInt(value)?"int":"float";
  if(Array.isArray(value)){
    if(!value.length)return "unknown[]";
    const types=new Set(value.map(inferType));
    if(types.size!==1)return "mixed[]";
    const [inner]=types;
    return inner.endsWith("[]")?`${inner.slice(0,-2)}[][]`:`${inner}[]`;
  }
  if(value===null)return "null";
  return "object";
}
function shape(value){
  if(Array.isArray(value))return value.map(shape);
  if(value&&typeof value==="object")return Object.keys(value).sort();
  return inferType(value);
}
function decodeInput(value){
  if(typeof value!=="string")return {value,encoded:false,valid:true};
  try{return {value:JSON.parse(value),encoded:true,valid:true};}
  catch{return {value,encoded:true,valid:false};}
}
function signatureArity(code,name){
  const escaped=name.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  const match=code.match(new RegExp(`(?:def|async\\s+def)\\s+${escaped}\\s*\\(([^)]*)\\)`));
  if(!match)return null;
  const parameters=match[1].split(",").map(value=>value.trim()).filter(Boolean)
    .filter(value=>!value.startsWith("self")&&!value.startsWith("cls"));
  return parameters.length;
}
function candidate(question){
  const cases=Array.isArray(question.test_cases)?question.test_cases:[];
  const name=typeof question.function_name==="string"?question.function_name:"";
  const solution=question.solution&&typeof question.solution==="object"?question.solution:{};
  const code=typeof solution.code==="string"?solution.code:"";
  const arity=signatureArity(code,name);
  const decoded=cases.map(test=>decodeInput(test?.input));
  const inputs=decoded.map(item=>item.value);
  const expected=cases.map(test=>test?.expected);
  const reasons=[];
  if(!name)reasons.push("missing function_name");
  if(!code)reasons.push("missing reference solution code");
  if(!cases.length)reasons.push("missing test cases");
  if(arity===null)reasons.push("reference signature is not explicit");
  if(cases.some((test,index)=>!test||!decoded[index].valid||!Array.isArray(decoded[index].value)||!("expected" in test)))reasons.push("test case is not an explicit argument/expected pair");
  if(decoded.some(item=>!item.valid))reasons.push("input is not valid JSON");
  const first=inputs[0];
  const parameterValues=arity===1?[first]:Array.isArray(first)?first:[];
  const parameterTypes=parameterValues.map(inferType);
  if(parameterTypes.some(type=>["object","null","mixed[]","unknown[]"].includes(type)))reasons.push("ambiguous parameter type");
  const returnTypes=new Set(expected.map(inferType));
  if(returnTypes.size!==1||returnTypes.has("object")||returnTypes.has("null")||returnTypes.has("mixed[]"))reasons.push("ambiguous return type");
  if(inputs.some(input=>arity===null||arity===0||arity>1&&(!Array.isArray(input)||input.length!==arity)))reasons.push("parameter arity is not explicit");
  const receiver=/\bclass\s+Solution\b/.test(code)?"solution":"free";
  const browserFunction=(!reasons.length)?{
    name,
    parameters:parameterTypes.map((type,index)=>({name:`arg${index+1}`,type})),
    return_type:[...returnTypes][0],
    receiver
  }:null;
  return {
    question_id:question.id||null,
    title:question.title||null,
    source_language:solution.language||null,
    browser_function:browserFunction,
    signature:{arity,argument_mode:arity===1?"single_value":arity===null?"unknown":"positional_values"},
    evidence:{function_name:Boolean(name),reference_solution:Boolean(code),test_case_count:cases.length,input_shape:first===undefined?null:shape(first),expected_shape:expected[0]===undefined?null:shape(expected[0])},
    status:browserFunction?"CANDIDATE_SHAPE_VALIDATED":"AMBIGUOUS",
    reasons,
    validation:{reference_solution_executed:false,deliberately_wrong_solution_executed:false,publication_status:"UNVERIFIED"}
  };
}
const coding=questions.filter(question=>question?.type==="coding");
const reports=coding.filter(question=>question?.function_name).map(candidate);
function classify(question){
  const type=question?.type||"unknown";
  const hasFunction=typeof question?.function_name==="string"&&question.function_name.length>0;
  const hasCases=Array.isArray(question?.test_cases)&&question.test_cases.length>0;
  const hasReference=typeof question?.solution?.code==="string"&&question.solution.code.length>0;
  const mode=type!=="coding"?"noncoding_grader":hasFunction?"function_contract":hasCases?"standard_io_candidate":"unclassified_coding";
  const sourceLanguage=question?.solution?.language||null;
  const supportedLanguage=(["c","cpp","python","java"].includes(sourceLanguage))?sourceLanguage:null;
  const completeness=mode==="function_contract"?"requires_contract_audit":mode==="standard_io_candidate"?"requires_io_contract":mode==="noncoding_grader"?"not_code_execution":"missing_execution_evidence";
  return {
    question_id:question?.id||null,
    source_content_sha256:sha256(question),
    domain:type,
    topic:question?.topic||question?.skill||null,
    difficulty:question?.difficulty||null,
    companies:Array.isArray(question?.companies)?question.companies:[],
    execution_mode:mode,
    source_language:sourceLanguage,
    language_availability:{c:supportedLanguage==="c",cpp:supportedLanguage==="cpp",python:supportedLanguage==="python",java:supportedLanguage==="java"},
    contract_completeness:completeness,
    evidence:{has_function_name:hasFunction,has_test_cases:hasCases,has_reference_solution:hasReference,trust_status:question?.trust_status||null}
  };
}
const report={
  registry_version:"bountycode-contract-registry/v1",
  source_file:source,
  source_content_sha256:sha256(sourceBytes),
  generated_at:new Date().toISOString(),
  policy:"Candidates are sidecar evidence only; original question content, provenance and trust status are unchanged.",
  totals:{questions_inspected:questions.length,coding_questions:coding.length,questions_with_function_name:reports.length,candidates:reports.filter(x=>x.status==="CANDIDATE_SHAPE_VALIDATED").length,ambiguous:reports.filter(x=>x.status==="AMBIGUOUS").length},
  coverage:{languages:["c","cpp","python","java"],types:["int","float","bool","string","int[]","float[]","bool[]","string[]","int[][]","object"]},
  questions:reports,
  classifications:questions.map(classify)
};
mkdirSync(dirname(output),{recursive:true});
writeFileSync(output,JSON.stringify(report,null,2)+"\n");
console.log(JSON.stringify(report.totals));
