import React,{useEffect,useRef} from 'react';
import {mountStudio} from './studio.mjs';
import './studio.css';
// api must be a stable authenticated host adapter. Preview is never enabled here.
export default function DiscoveryStudio({api,canonicalJourney,onExit,onOpenActivity}){
 const node=useRef(null),mounted=useRef(null);
 useEffect(()=>{if(!api)return;const instance=mountStudio(node.current,api,{onExit,onOpenActivity});mounted.current=instance;return()=>{instance.destroy();mounted.current=null}},[api,onExit,onOpenActivity]);
 useEffect(()=>{mounted.current?.setJourney(canonicalJourney??null)},[canonicalJourney,api,onExit,onOpenActivity]);
 return <div ref={node} className="bcg-host"/>;
}
