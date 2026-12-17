import {useLayoutEffect,useRef,type RefObject} from "react";
import type {SearchState} from "./launchModel";

// The moving cursor has its own layer. It never affects layout or algorithm state.
export function useSearchCursor(root:RefObject<HTMLDivElement|null>,state:SearchState){
 const prev=useRef<number|null>(null);
 useLayoutEffect(()=>{
  const grid=root.current;
  const cursor=grid?.querySelector<HTMLElement>(".fb-search-cursor");
  if(!grid||!cursor)return;
  const index=state.mid;
  function position(animate:boolean){
   const cell=index===null?null:grid!.querySelectorAll<HTMLElement>(".bs-cell")[index];
   if(!cell){cursor!.hidden=true;return;}
   cursor!.hidden=false;
   if(!animate)cursor!.style.transition="none";else cursor!.style.removeProperty("transition");
   cursor!.style.width=cell.offsetWidth+"px";cursor!.style.height=cell.offsetHeight+"px";
   cursor!.style.transform="translate("+cell.offsetLeft+"px,"+cell.offsetTop+"px)";
   if(!animate){void cursor!.offsetWidth;cursor!.style.removeProperty("transition");}
  }
  position(prev.current!==null&&index!==null);
  prev.current=index;
  let initial=true;
  const ro=typeof ResizeObserver!=="undefined"?new ResizeObserver(()=>{if(initial){initial=false;return;}position(false);}):null;
  ro?.observe(grid);
  return ()=>ro?.disconnect();
 },[root,state.mid]);
}
