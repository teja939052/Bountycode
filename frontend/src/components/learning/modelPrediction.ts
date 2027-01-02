/** Public formative predictions compare the actual computed outcome, not a
 * JavaScript object stringification or a hidden assessment key. */
export type PredictionValue = number|string|boolean|null|(number|string|boolean|null)[];
export type PredictionProjection = "promoted-and-stored"|"break-even-units"|"last-iterator-request"|"acyclic"|"group-keys"|"stored-row-count"|"composite-join-keys"|"join-row-count"|"self-join-reporting-ids"|"scalar-subquery-result"|"in-subquery-truth"|"derived-table-group-count"|"cte-row-count"|"exists-customer-ids"|"correlated-mean-ids"|"all-comparison-truth"|"union-row-count"|"primary-key-accepted-count"|"foreign-key-accepted-count"|"unique-accepted-count"|"check-accepted-count"|"insert-row-count"|"updated-row-count"|"deleted-row-count"|"created-table-row-count"|"transaction-decision"|"savepoint-result"|"index-prefix-length"|"index-maintenance-count"|"explain-mode"|"sargable-range-shape"|"rank-peer-position";
type ModelOutcome={result:unknown;rows?:unknown};
const scalar=(x:unknown):x is number|string|boolean|null => x===null||typeof x==="string"||typeof x==="boolean"||(typeof x==="number"&&Number.isFinite(x));
export function projectPrediction(run:ModelOutcome,projection?:PredictionProjection):PredictionValue {
 const result=run.result;
 const object=result!==null&&typeof result==="object"&&!Array.isArray(result)?result as Record<string,unknown>:undefined;
 let value:unknown=result;
 switch(projection){
  case "promoted-and-stored":value=[object?.sum,object?.stored];break;
  case "break-even-units":value=Array.isArray(object?.plans)?object.plans.map(plan=>plan&&typeof plan==="object"?(plan as Record<string,unknown>).breakEvenUnits:undefined):undefined;break;
  case "last-iterator-request":value=object?.requested===0?"No requests":object?.stopIteration===true?"StopIteration":Array.isArray(object?.yielded)?object.yielded.at(-1):undefined;break;
  case "acyclic":value=result!==null?"yes":"no";break;
  case "group-keys":value=Array.isArray(result)?result.map(row=>Array.isArray(row)?row[0]:undefined):undefined;break;
  case "stored-row-count":value=Array.isArray(run.rows)?run.rows.length:undefined;break;
  case "composite-join-keys":value=Array.isArray(result)?result.map(row=>Array.isArray(row)&&Array.isArray(row[0])?row[0].join(":"):undefined):undefined;break;
  case "join-row-count":value=Array.isArray(result)?result.length:undefined;break;
  case "self-join-reporting-ids":value=Array.isArray(result)?result.filter(row=>Array.isArray(row)&&row[1]!==null&&Array.isArray(row[0])).map(row=>row[0][0]):undefined;break;
  case "scalar-subquery-result":value=result;break;
  case "in-subquery-truth":value=result;break;
  case "derived-table-group-count":value=result;break;
  case "cte-row-count":value=result;break;
  case "exists-customer-ids":value=result;break;
  case "correlated-mean-ids":value=result;break;
  case "all-comparison-truth":value=result;break;
  case "union-row-count":value=result;break;
  case "primary-key-accepted-count":value=result;break;
  case "foreign-key-accepted-count":value=result;break;
  case "unique-accepted-count":value=result;break;
  case "check-accepted-count":value=result;break;
  case "insert-row-count":value=result;break;
  case "updated-row-count":value=result;break;
  case "deleted-row-count":value=result;break;
  case "created-table-row-count":value=result;break;
  case "transaction-decision":value=result;break;
  case "savepoint-result":value=result;break;
  case "index-prefix-length":value=result;break;
  case "index-maintenance-count":value=result;break;
  case "explain-mode":value=result;break;
  case "sargable-range-shape":value=result;break;
  case "rank-peer-position":value=result;break;
 }
 if(scalar(value))return value;
 if(Array.isArray(value)&&value.every(scalar))return value;
 throw Error("This teaching model does not provide a supported prediction outcome.");
}
export function displayPrediction(value:PredictionValue):string {
 return Array.isArray(value)?JSON.stringify(value):value===null?"NULL":String(value);
}
export function predictionMatches(input:string,value:PredictionValue):boolean {
 const normalized=input.trim();
 if(!normalized)return false;
 if(Array.isArray(value)){
  try{
   const parsed=JSON.parse(normalized.startsWith("[")?normalized:"["+normalized+"]");
   return Array.isArray(parsed)&&parsed.length===value.length&&parsed.every((item,index)=>item===value[index]);
  }catch{return false;}
 }
 if(value===null)return normalized.toUpperCase()==="NULL";
 if(typeof value==="number")return Number(normalized)===value;
 if(typeof value==="boolean")return normalized.toLowerCase()===String(value);
 return normalized===value;
}
