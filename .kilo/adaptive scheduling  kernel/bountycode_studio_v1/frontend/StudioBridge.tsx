import {useEffect,useRef} from 'react';
import {mountStudio} from './studio.js';
import './studio.css';
export type StudioTransport=(path:string,body:Record<string,unknown>)=>Promise<unknown>;
export function StudioBridge({transport,initialFamily='stack'}:{transport:StudioTransport;initialFamily?:string}){
 const host=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(host.current)return mountStudio(host.current,{transport,initialFamily});},[transport,initialFamily]);
 return <div ref={host}/>;
}
