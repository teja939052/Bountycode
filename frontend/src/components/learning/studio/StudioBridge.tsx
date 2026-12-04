import {useEffect,useRef} from 'react';
import {mountStudio} from './studio.js';
import './studio.css';
export type StudioTransport=(path:string,body:Record<string,unknown>)=>Promise<unknown>;
export function StudioBridge({transport,initialFamily='stack',onReady,onError}:{transport:StudioTransport;initialFamily?:string;onReady?:()=>void;onError?:(msg:string)=>void}){
 const host=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  if(!host.current)return;
  const dispose=mountStudio(host.current,{
   transport:async(path:string,body:Record<string,unknown>)=>{
    try{
     const result=await transport(path,body);
     onReady?.();
     return result;
    }catch(e:any){
     onError?.(e.message??String(e));
     throw e;
   }
   },
   initialFamily,
  });
  return ()=>dispose();
 },[transport,initialFamily,onReady,onError]);
 return <div ref={host}/>;
}
