import {useEffect,type RefObject} from "react";

export function usePublicMotion(root:RefObject<HTMLDivElement|null>,ready:boolean,kind:"landing"|"auth"){
 useEffect(()=>{
  const scope=root.current;
  if(!scope||!ready||typeof window.matchMedia!=="function")return;
  const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
  let cancelled=false,cleanup:(()=>void)|undefined,loading=false;
  function stop(){cleanup?.();cleanup=undefined;}
  async function setup(){
   if(cancelled||reduce.matches||cleanup||loading)return;
   loading=true;
   try{
    const {gsap}=await import("gsap");
    if(cancelled||reduce.matches)return;
    const plugin=kind==="landing"?await import("gsap/ScrollTrigger"):null;
    if(cancelled||reduce.matches)return;
    if(plugin)gsap.registerPlugin(plugin.ScrollTrigger);
    const mm=gsap.matchMedia();
    cleanup=()=>{mm.revert();delete scope.dataset.fbGsap;};
    try{
     mm.add({desktop:"(min-width: 851px)",mobile:"(max-width: 850px)"},context=>{
      const desktop=Boolean(context.conditions?.desktop);
      const all=(selector:string)=>Array.from(scope.querySelectorAll<HTMLElement|SVGElement>(selector));
      const one=(selector:string)=>scope.querySelector<HTMLElement|SVGElement>(selector);
      scope.dataset.fbGsap="yes";
      if(kind==="auth"){
       if(desktop){
        const plate=one(".fb-auth-plate");
        const lines=all(".fb-auth-trace");
        const folds=all(".fb-auth-fold i");
        if(plate&&folds.length){
         const tl=gsap.timeline();
         tl.fromTo(folds,{scaleX:1},{scaleX:0,duration:.64,stagger:.08,ease:"power3.inOut"},0);
         tl.fromTo(lines,{strokeDashoffset:1},{strokeDashoffset:0,duration:.72,stagger:.12,ease:"power2.inOut"},.28);
        }

       }
       // Authentication controls are never hidden or animated into position.
       return;
      }
      const hero=one(".fb-title-ink path");
      if(hero)gsap.fromTo(hero,{strokeDashoffset:1},{strokeDashoffset:0,duration:.85,ease:"power2.inOut"});
      const word=one(".fb-hero-word");
      if(word&&desktop&&window.scrollY<80)gsap.fromTo(word,{yPercent:22},{yPercent:0,duration:.75,ease:"power3.out",clearProps:"transform"});
      const strip=all(".fb-spectrum-rule i");
      if(strip.length)gsap.fromTo(strip,{scaleX:.2},{scaleX:1,duration:.65,stagger:.08,ease:"power3.out",transformOrigin:"left"});
      const progress=one(".fb-reading-progress i");
      if(progress)gsap.fromTo(progress,{scaleX:0},{scaleX:1,ease:"none",scrollTrigger:{trigger:scope,start:"top top",end:"bottom bottom",scrub:true}});
      all(".fb-chapter-index").forEach(el=>{
       const rule=el.querySelector(".fb-chapter-rule");
       if(rule)gsap.fromTo(rule,{scaleX:.12},{scaleX:1,ease:"none",scrollTrigger:{trigger:el,start:"top 96%",end:"top 50%",scrub:desktop?.35:true}});
      });
      all(".fb-impression").forEach((el)=>{
       const line=el.querySelector(".fb-press-thread i");
       const marks=Array.from(el.querySelectorAll(".fb-press-ruler .added"));
       const tl=gsap.timeline({scrollTrigger:{trigger:el,start:"top 94%",end:"top 48%",scrub:desktop?.4:true}});
       if(line)tl.fromTo(line,{scaleX:.05},{scaleX:1,duration:1,ease:"none"},0);
       if(marks.length)tl.fromTo(marks,{scaleX:.15},{scaleX:1,duration:.6,stagger:.1,ease:"none",transformOrigin:"left"},.12);
       if(desktop)tl.fromTo(el,{y:12},{y:0,duration:1,ease:"none"},0);
      });
      // No opacity gating: content remains legible even if a frame stalls.
      if(desktop)all(".fb-chapter-grid,.fb-section-head,.fb-subjects").forEach(el=>{
       gsap.fromTo(el,{y:12},{y:0,duration:.65,ease:"power3.out",clearProps:"transform",scrollTrigger:{trigger:el,start:"top 90%",once:true}});
      });
      const paths=all(".fb-final-engraving path");
      if(paths.length)gsap.fromTo(paths,{strokeDashoffset:1},{strokeDashoffset:0,duration:.8,stagger:.15,ease:"power2.inOut",scrollTrigger:{trigger:paths[0].closest(".fb-end")!,start:"top 88%",once:true}});
      plugin?.ScrollTrigger.refresh();
     },scope);
    }catch(error){stop();throw error;}
   }catch{/* static design remains functional */}
   finally{loading=false;}
  }
  function change(){if(reduce.matches)stop();else void setup();}
  reduce.addEventListener?.("change",change);
  void setup();
  return ()=>{cancelled=true;reduce.removeEventListener?.("change",change);stop();};
 },[root,ready,kind]);
}
