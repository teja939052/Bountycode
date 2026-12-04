import {useLayoutEffect,useRef} from 'react';
import gsap from 'gsap';
export function useEntrance(){const ref=useRef(null);useLayoutEffect(()=>{const media=gsap.matchMedia();media.add('(prefers-reduced-motion: no-preference)',()=>{gsap.fromTo(ref.current.querySelectorAll('[data-enter]'),{opacity:0,y:14},{opacity:1,y:0,duration:.45,stagger:.07,ease:'power2.out'});});return()=>media.revert();},[]);return ref;}
export function useStateMotion(revision){const ref=useRef(null);useLayoutEffect(()=>{const media=gsap.matchMedia();media.add('(prefers-reduced-motion: no-preference)',()=>{gsap.fromTo(ref.current,{opacity:.72},{opacity:1,duration:.24});});return()=>media.revert();},[revision]);return ref;}
