import {useEffect,useRef,useState,type MutableRefObject} from "react";
import {gsap} from "gsap";
import {DESKTOP_MOTION} from "./cinematicModel";
import type {SculptureState} from "./KineticSculpture";

export type CinematicDriver=SculptureState&{draw?:()=>void};
export default function KineticWorld({driver,enabled}:{driver:MutableRefObject<CinematicDriver>;enabled:boolean}){
 const host=useRef<HTMLDivElement>(null);
 const [ready,setReady]=useState(false);
 useEffect(()=>{
  const el=host.current;if(!el||!enabled||!window.matchMedia)return;
  const query=window.matchMedia(DESKTOP_MOTION);
  let generation=0,release=()=>{},observer:IntersectionObserver|undefined;
  async function mount(){
   const id=++generation;release();release=()=>{};setReady(false);
   const nav=navigator as Navigator&{deviceMemory?:number;connection?:{saveData?:boolean;effectiveType?:string}};
   if(!query.matches||nav.connection?.saveData||/2g/.test(nav.connection?.effectiveType||"")||(nav.deviceMemory!==undefined&&nav.deviceMemory<4)||(nav.hardwareConcurrency>0&&nav.hardwareConcurrency<4))return;
   try{
    const {createSculpture}=await import("./KineticSculpture");
    if(id!==generation||!query.matches)return;
    let tween:ReturnType<typeof gsap.to>|undefined;
    const world=createSculpture(el!,driver.current,()=>{if(id===generation){release();setReady(false)}},()=>{if(id===generation)setReady(true)});
    driver.current.draw=world.request;
    release=()=>{tween?.kill();if(driver.current.draw===world.request)delete driver.current.draw;world.dispose()};
    driver.current.arrival=driver.current.progress<.02?0:1;
    world.request();
    if(driver.current.arrival===0)tween=gsap.to(driver.current,{arrival:1,duration:1.55,ease:"power3.out",onUpdate:world.request});
   }catch{if(id===generation)setReady(false)}
  }
  function begin(){
   observer?.disconnect();
   if(!query.matches){generation++;release();release=()=>{};setReady(false);return}
   if(typeof IntersectionObserver!=="undefined"){
    observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){observer?.disconnect();void mount()}},{rootMargin:"150px"});
    observer.observe(el!);
   }else void mount();
  }
  query.addEventListener("change",begin);begin();
  return()=>{generation++;observer?.disconnect();query.removeEventListener("change",begin);release()};
 },[driver,enabled]);
 return <div ref={host} className="bcx-world" data-world={ready&&enabled?"ready":"fallback"} aria-hidden="true"/>;
}
