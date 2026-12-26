import {useLayoutEffect,useRef,useState} from "react";
/** SVG coordinates and anchors share one measured layout; no per-frame DOM measurement. */
export function useStageWidth(){
 const ref=useRef<HTMLDivElement>(null),[width,setWidth]=useState(640);
 useLayoutEffect(()=>{const el=ref.current;if(!el)return;const measure=()=>{const n=Math.round(el.getBoundingClientRect().width);if(n>0)setWidth(old=>old===Math.max(260,n)?old:Math.max(260,n))};measure();
  if(typeof ResizeObserver!=="undefined"){const observer=new ResizeObserver(measure);observer.observe(el);return()=>observer.disconnect()}
  window.addEventListener("resize",measure);return()=>window.removeEventListener("resize",measure);
 },[]);
 return {ref,width};
}
