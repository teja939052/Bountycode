import {useLayoutEffect,type RefObject,type MutableRefObject} from "react";
import {gsap} from "gsap";
import {ScrollTrigger} from "gsap/ScrollTrigger";
import {ScrollSmoother} from "gsap/ScrollSmoother";
import {DESKTOP_MOTION,FINE_MOTION,magneticOffset,clamp,FILM_DURATION} from "./cinematicModel";
import type {CinematicDriver} from "./KineticWorld";

type Props={root:RefObject<HTMLDivElement>;driver:MutableRefObject<CinematicDriver>;enabled:boolean};
export function useCinematicMotion({root,driver,enabled}:Props){
 useLayoutEffect(()=>{
  const el=root.current;
  if(!el||!enabled||!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger,ScrollSmoother);
  const mm=gsap.matchMedia();
  mm.add(DESKTOP_MOTION,()=>{
   const stage=el.querySelector<HTMLElement>(".bcx-stage"),film=el.querySelector<HTMLElement>(".bcx-film");
   const wrapper=el.querySelector<HTMLElement>(".bcx-smooth-wrapper"),content=el.querySelector<HTMLElement>(".bcx-smooth-content");
   if(!stage||!film||!wrapper||!content)return;
   let smoother:ReturnType<typeof ScrollSmoother.create>|undefined;
   let context:ReturnType<typeof gsap.context>|undefined;
   let stopped=false;
   const reset=()=>{
    if(stopped)return;stopped=true;el.removeEventListener("click",anchor);
    context?.revert();smoother?.kill();el.removeAttribute("data-cinematic");
    driver.current.progress=0;driver.current.draw?.();
   };
   function anchor(event:MouseEvent){
    if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
    const link=(event.target as Element)?.closest<HTMLAnchorElement>('a[href^="#"]');
    if(!link||!smoother)return;
    const id=link.getAttribute("href")?.slice(1);const target=id&&document.getElementById(id);
    if(!target||!el!.contains(target))return;
    event.preventDefault();
    if(!target.hasAttribute("tabindex"))target.setAttribute("tabindex","-1");
    target.focus({preventScroll:true});smoother.scrollTo(target,true,"top 76px");
    history.pushState(history.state,"","#"+id);
   }
   try{
    el.setAttribute("data-cinematic","true");
    // Smoother is scoped to this route. Native input, keyboard and scrollbar
    // remain authoritative. The header, cursor and OAuth overlay stay outside.
    smoother=ScrollSmoother.create({wrapper,content,smooth:.78,smoothTouch:false,effects:false,normalizeScroll:false});
    context=gsap.context(()=>{
     const panels=gsap.utils.toArray<HTMLElement>(".bcx-scene");
     const indicators=gsap.utils.toArray<HTMLElement>(".bcx-indicator");
     gsap.set(panels.slice(1),{autoAlpha:0});
     gsap.set(indicators.slice(1),{opacity:.35});
     gsap.set(".bcx-meter",{scaleX:0,transformOrigin:"left center"});
     gsap.fromTo(panels[0].querySelectorAll(".bcx-line"),{yPercent:105},{yPercent:0,duration:.95,ease:"power4.out",stagger:.095,clearProps:"transform"});
     gsap.fromTo(".bcx-scene-0 .bcx-description,.bcx-actions",{y:18,opacity:.65},{y:0,opacity:1,duration:.65,delay:.2,ease:"power3.out",clearProps:"transform,opacity"});
     // Reserve the full scroll distance in CSS before the first paint.
     // ScrollTrigger pins the stage but never adds a second spacer height.
     const tl=gsap.timeline({defaults:{ease:"none"},scrollTrigger:{trigger:film,start:"top 76px",end:"bottom bottom",pin:stage,pinSpacing:false,scrub:true,invalidateOnRefresh:true}});
     tl.to(driver.current,{progress:3,duration:FILM_DURATION,onUpdate:()=>driver.current.draw?.()},0);
     tl.to(".bcx-meter",{scaleX:1,duration:FILM_DURATION},0);
     tl.to(".bcx-svg-sculpture",{rotation:108,scale:1.04,svgOrigin:"330 330",duration:FILM_DURATION},0)
       .to(".bcx-svg-dial",{rotation:-48,svgOrigin:"330 330",duration:FILM_DURATION},0)
       .to(".bcx-svg-ribbon",{opacity:.8,duration:.35,stagger:.08},.35)
       .to(".bcx-svg-ribbon",{opacity:1,duration:.5,stagger:.08},1.35);
     [{at:.83,from:0,to:1,color:"#301c35"},{at:1.88,from:1,to:2,color:"#183b37"}].forEach(({at,from,to,color})=>{
      tl.to(panels[from].querySelectorAll(".bcx-line"),{yPercent:-115,duration:.29,stagger:.045,ease:"power3.in"},at)
        .to(panels[from].querySelectorAll(".bcx-overline,.bcx-description,.bcx-note"),{y:-24,opacity:0,duration:.30},at)
        .set(panels[from],{autoAlpha:0},at+.40)
        .set(panels[to],{autoAlpha:1},at+.38)
        .fromTo(panels[to].querySelectorAll(".bcx-line"),{yPercent:110},{yPercent:0,duration:.5,stagger:.065,ease:"power4.out",immediateRender:false},at+.37)
        .fromTo(panels[to].querySelectorAll(".bcx-overline,.bcx-description,.bcx-note"),{y:20,opacity:0},{y:0,opacity:1,duration:.42,stagger:.035,immediateRender:false},at+.47)
        .to(stage,{"--bcx-ambient":color,duration:.90},at)
        .to(indicators[from],{opacity:.35,duration:.25},at+.3)
        .to(indicators[to],{opacity:1,duration:.25},at+.3);
     });
     const manifesto=el.querySelector(".bt-manifesto");
     if(manifesto)gsap.fromTo(".bcx-manifesto-word",{yPercent:105},{yPercent:0,stagger:.12,ease:"none",scrollTrigger:{trigger:manifesto,start:"top 92%",end:"top 28%",scrub:true}});
     gsap.utils.toArray<HTMLElement>(".bt-chapter").forEach(chapter=>{
      const word=chapter.querySelector(".bt-chapter-word"),glyph=chapter.querySelector(".bt-chapter-glyph"),copy=chapter.querySelector(".bt-chapter-copy");
      if(word&&glyph&&copy)gsap.timeline({scrollTrigger:{trigger:chapter,start:"top bottom",end:"bottom top",scrub:true},defaults:{ease:"none"}})
       .fromTo(word,{xPercent:-10},{xPercent:9,duration:1},0)
       .fromTo(glyph,{yPercent:24,rotation:-12},{yPercent:-24,rotation:12,duration:1},0)
       .fromTo(copy,{y:22},{y:-15,duration:1},0);
     });
     gsap.fromTo(".bt-path-fill",{scaleY:0},{scaleY:1,transformOrigin:"top",ease:"none",scrollTrigger:{trigger:".bt-journey",start:"top 65%",end:"bottom 65%",scrub:true}});
     gsap.fromTo(".bt-end h2",{scale:.86,y:24},{scale:1,y:0,transformOrigin:"left center",ease:"none",scrollTrigger:{trigger:".bt-end",start:"top bottom",end:"top 25%",scrub:true}});
    },el);
    el.addEventListener("click",anchor);
    ScrollTrigger.refresh();
   }catch(error){reset();console.warn("BountyCode motion fell back to native scrolling",error)}
   return reset;
  });
  mm.add("(max-width: 999px) and (prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    gsap.fromTo(".bcx-svg-sculpture",{rotation:-12,scale:.92},{rotation:45,scale:1.08,svgOrigin:"330 330",ease:"none",scrollTrigger:{trigger:".bcx-film",start:"top 10%",end:"bottom 30%",scrub:.2}});
    gsap.fromTo(".bcx-svg-dial",{rotation:0},{rotation:-36,svgOrigin:"330 330",ease:"none",scrollTrigger:{trigger:".bcx-film",start:"top 10%",end:"bottom 30%",scrub:.2}});
   },el);return()=>ctx.revert();
  });
  mm.add(FINE_MOTION,()=>{
   const cursor=el.querySelector<HTMLElement>(".bcx-cursor");
   const visual=el.querySelector<HTMLElement>(".bcx-visual");
   const targets=Array.from(el.querySelectorAll<HTMLElement>("[data-magnetic]"));
   const ctx=gsap.context(()=>{},el);
   const dispose:(()=>void)[]=[];
   ctx.add(()=>{
    if(cursor){
     gsap.set(cursor,{xPercent:-50,yPercent:-50,autoAlpha:0});
     const x=gsap.quickTo(cursor,"x",{duration:.28,ease:"power3.out"}),y=gsap.quickTo(cursor,"y",{duration:.28,ease:"power3.out"});
     const scale=gsap.quickTo(cursor,"scale",{duration:.22,ease:"power2.out"});
     let shown=false;
     const move=(event:PointerEvent)=>{
      if(event.pointerType==="touch")return;
      if(!shown){shown=true;gsap.set(cursor,{autoAlpha:1})}
      x(event.clientX);y(event.clientY);
      const target=event.target instanceof Element?event.target.closest("a,button,summary"):null;scale(target?1.65:1);
     };
     const hide=()=>{shown=false;gsap.set(cursor,{autoAlpha:0})};
     el.addEventListener("pointermove",move);el.addEventListener("pointerleave",hide);window.addEventListener("blur",hide);
     dispose.push(()=>{el.removeEventListener("pointermove",move);el.removeEventListener("pointerleave",hide);window.removeEventListener("blur",hide);x.tween.kill();y.tween.kill();scale.tween.kill()});
    }
    for(const target of targets){
     const inner=target.querySelector<HTMLElement>("[data-magnetic-inner]");if(!inner)continue;
     const x=gsap.quickTo(inner,"x",{duration:.35,ease:"power3.out"}),y=gsap.quickTo(inner,"y",{duration:.35,ease:"power3.out"});
     const move=(e:PointerEvent)=>{if(e.pointerType==="touch")return;const r=target.getBoundingClientRect(),p=magneticOffset(e.clientX,e.clientY,r.left,r.top,r.width,r.height);x(p.x);y(p.y)};
     const leave=()=>{x(0);y(0)};
     target.addEventListener("pointermove",move);target.addEventListener("pointerleave",leave);target.addEventListener("blur",leave);
     dispose.push(()=>{target.removeEventListener("pointermove",move);target.removeEventListener("pointerleave",leave);target.removeEventListener("blur",leave);x.tween.kill();y.tween.kill();gsap.set(inner,{clearProps:"transform"})});
    }
    if(visual){
     const update=()=>driver.current.draw?.();
     const x=gsap.quickTo(driver.current,"pointerX",{duration:.7,ease:"power3.out",onUpdate:update}),y=gsap.quickTo(driver.current,"pointerY",{duration:.7,ease:"power3.out",onUpdate:update});
     const move=(e:PointerEvent)=>{if(e.pointerType==="touch")return;const r=visual.getBoundingClientRect();if(r.width&&r.height){x(clamp((e.clientX-r.left)/r.width*2-1,-1,1));y(clamp((e.clientY-r.top)/r.height*2-1,-1,1))}};
     const leave=()=>{x(0);y(0)};
     visual.addEventListener("pointermove",move);visual.addEventListener("pointerleave",leave);
     dispose.push(()=>{visual.removeEventListener("pointermove",move);visual.removeEventListener("pointerleave",leave);x.tween.kill();y.tween.kill();driver.current.pointerX=0;driver.current.pointerY=0;update()});
    }
   });
   return()=>{dispose.forEach(fn=>fn());ctx.revert()};
  });
  return()=>mm.revert();
 },[root,driver,enabled]);
}
