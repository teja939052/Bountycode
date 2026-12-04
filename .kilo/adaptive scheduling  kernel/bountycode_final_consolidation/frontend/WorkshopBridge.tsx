import {useEffect,useRef} from 'react';
import {mountWorkshop} from './workshop.js';
import './workshop.css';
export function WorkshopBridge({transport}:{transport:(path:string,body:Record<string,unknown>)=>Promise<unknown>}){const root=useRef<HTMLDivElement>(null);useEffect(()=>{if(root.current)return mountWorkshop(root.current,{transport});},[transport]);return <div ref={root}/>;}
