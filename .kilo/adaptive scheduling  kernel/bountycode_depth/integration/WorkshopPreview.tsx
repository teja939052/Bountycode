import {WorkshopBridge} from '@/components/learning/studio/WorkshopBridge';
import {requestWithRetry} from '@/services/api/request';
const transport=(path:string,body:Record<string,unknown>)=>requestWithRetry('/api/learning-studio'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
export function WorkshopPreview(){return <WorkshopBridge transport={transport}/>;}
