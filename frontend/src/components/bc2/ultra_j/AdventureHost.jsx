import React,{useEffect,useRef} from 'react';import {mountAdventure} from './shell.mjs';import artUrl from './landscape.svg';import './theme.css';
// Supply authenticated, server-filtered catalog and canonical projections. No preview in production host.
export default function AdventureHost({items,journey,stats,openLesson,openDiscovery}){const ref=useRef(null);useEffect(()=>{const ui=mountAdventure(ref.current,{items,journey,stats,openLesson,openDiscovery,artUrl});return ()=>ui.destroy()},[items,journey,stats,openLesson,openDiscovery]);return <div ref={ref}/>}
