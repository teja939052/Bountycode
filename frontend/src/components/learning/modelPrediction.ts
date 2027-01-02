/** Public formative predictions compare the actual computed outcome, not a
 * JavaScript object stringification or a hidden assessment key. */
export type PredictionValue = number|string|boolean|null|(number|string|boolean|null)[];
export type PredictionProjection = "promoted-and-stored"|"break-even-units"|"last-iterator-request"|"acyclic"|"group-keys"|"stored-row-count";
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

// Format check for the rolling-window transfer; never compares with an answer.
export function validWindowPrediction(input:string,output:string){
 const value=input.trim();
 if(output==="sum")return /^[+-]?\d+$/.test(value)&&Number.isSafeInteger(Number(value));
 if(output!=="start-and-sum")return false;
 try{
  const pair=JSON.parse(value.startsWith("[")?value:"["+value+"]");
  return Array.isArray(pair)&&pair.length===2&&pair.every(Number.isSafeInteger);
 }catch{return false;}
}
