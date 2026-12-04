import {useEffect,useRef} from 'react';
import {requestWithRetry} from '@/services/api/request';
import {mountCurriculum} from '@/components/learning/studio/curriculum.js';
import '@/components/learning/studio/curriculum.css';
import '@/components/learning/studio/studio.css';

// Server remains the authorization gate. Mount only within the existing internal preview route.
const transport=(path:string,body:Record<string,unknown>)=>requestWithRetry('/api/learning-studio/curriculum'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)},path==='/start'?1:3);
const compiler=(body:{code:string;language:string;stdin:string;timeout:number})=>requestWithRetry('/api/v1/compiler/execute',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)},1);
export function CurriculumPreview(){
 const host=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(host.current)return mountCurriculum(host.current,{transport,compiler,preview:true});},[]);
 return <div ref={host}/>;
}
export default CurriculumPreview;
