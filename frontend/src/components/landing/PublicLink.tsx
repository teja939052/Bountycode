import {Link,useLocation,useNavigate,type LinkProps} from "react-router-dom";
import {prepareAuthBackend} from "../../services/auth/supabaseClient";

type Transition={finished:Promise<void>;updateCallbackDone:Promise<void>;skipTransition?:()=>void};
type TransitionDocument=Document&{startViewTransition?:(callback:()=>void|Promise<void>)=>Transition};
const routeIds:Record<string,string>={"/":"home","/login":"login","/register":"register"};

function awaitRoute(id:string,skip:()=>void){
 return new Promise<void>(resolve=>{
  const ready=()=>Boolean(document.querySelector('[data-public-route="'+id+'"]'));
  if(ready()){resolve();return;}
  let timer=0;
  const observer=new MutationObserver(()=>{if(ready())finish(false);});
  function finish(timeout:boolean){observer.disconnect();window.clearTimeout(timer);if(timeout)skip();resolve();}
  observer.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["data-public-route"]});
  timer=window.setTimeout(()=>finish(true),280);
 });
}

/** Normal React Router links remain the baseline. The native transition is optional,
 * limited to public routes, and never holds up a slow route's render. */
export default function PublicLink(props:LinkProps){
 const navigate=useNavigate(),location=useLocation();
 const {onClick,onPointerEnter,onFocus,to,replace,state,target,...rest}=props;
 const prepare = () => {
  if (location.pathname === "/" && (to === "/login" || to === "/register")) prepareAuthBackend();
 };
 return <Link {...rest} to={to} replace={replace} state={state} target={target}
  onPointerEnter={event=>{onPointerEnter?.(event);prepare();}}
  onFocus={event=>{onFocus?.(event);prepare();}} onClick={event=>{
  onClick?.(event);
  const doc=document as TransitionDocument;
  if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||
   (target&&target!=="_self")||typeof to!=="string"||!routeIds[to]||!routeIds[location.pathname]||
   to===location.pathname||!doc.startViewTransition||!window.matchMedia||
   window.matchMedia("(prefers-reduced-motion: reduce)").matches||document.documentElement.dataset.bcPublicTransition)return;
  event.preventDefault();
  const destination=to;
  const html=document.documentElement;
  html.dataset.bcPublicTransition=to==="/"?"back":"forward";
  let committed=false,transition:Transition|undefined;
  function commit(){if(!committed){committed=true;void navigate(destination,{replace,state});}}
  function clear(){delete html.dataset.bcPublicTransition;}
  try{
   transition=doc.startViewTransition(async()=>{commit();await awaitRoute(routeIds[destination],()=>transition?.skipTransition?.());});
   void transition.updateCallbackDone.catch(()=>{commit();clear();});
   void transition.finished.catch(()=>{}).finally(clear);
  }catch{commit();clear();}
 }}/>;
}
