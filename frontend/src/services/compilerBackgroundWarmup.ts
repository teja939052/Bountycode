// Start just the runtime implied by actual compiler navigation intent. Keep
// the app shell cheap, and let the compiler route adopt the same warmup task.
import type {BrowserLanguage} from "./browserCompiler";
let scheduled=false;
type ConnectionLike={saveData?:boolean;effectiveType?:string};
function connectionAllowsWarmup() {
  const device=navigator as Navigator&{connection?:ConnectionLike;deviceMemory?:number};
  return navigator.onLine!==false&&!device.connection?.saveData&&
    !["slow-2g","2g","3g"].includes(device.connection?.effectiveType??"")&&
    (device.deviceMemory??Infinity)>2&&(device.hardwareConcurrency||Infinity)>2;
}
function compilerLanguage(path:string):BrowserLanguage|undefined {
  const match=/^\/compiler(?:\/(python|c|cpp|java))?\/?$/.exec(path);
  return match?(match[1]??"python") as BrowserLanguage:undefined;
}
function intendedLanguage(target:EventTarget|null):BrowserLanguage|undefined {
  if(!(target instanceof Element))return;
  const anchor=target.closest("a[href]");
  if(!anchor||anchor.hasAttribute("download"))return;
  try {
    const url=new URL(anchor.getAttribute("href")!,location.href);
    if(url.origin===location.origin)return compilerLanguage(url.pathname);
  }catch{/* ignore malformed links */}
}
export function scheduleCompilerBackgroundWarmup() {
  if(scheduled||typeof window==="undefined"||location.pathname.startsWith("/compiler"))return;
  scheduled=true;
  let active:{language:BrowserLanguage;controller:AbortController}|undefined;
  let pending:{language:BrowserLanguage;timer:number}|undefined;
  let warmed:{language:BrowserLanguage;until:number}|undefined;
  let disposed=false;
  const cancelPending=()=>{if(pending)window.clearTimeout(pending.timer);pending=undefined;};
  const cancelActive=()=>{const previous=active;active=undefined;previous?.controller.abort();};
  const stop=()=>{cancelPending();cancelActive();};
  const eligible=()=>!disposed&&!document.hidden&&connectionAllowsWarmup();
  const begin=(language:BrowserLanguage)=>{
    cancelPending();
    if(!eligible()||active?.language===language||
       (warmed?.language===language&&performance.now()<warmed.until))return;
    cancelActive();
    const task={language,controller:new AbortController()};
    active=task;
    const deadline=window.setTimeout(()=>task.controller.abort(),120000);
    void import("./browserCompiler").then(async({browserCompilerEnabled,canBackgroundCompile,prepareBrowserRuntime})=>{
      if(task.controller.signal.aborted||!eligible()||!canBackgroundCompile()||!browserCompilerEnabled(language))return;
      // On navigation the selected compiler joins the existing in-flight
      // preparation. Do not force work on low-memory or data-saving devices.
      await prepareBrowserRuntime(language,task.controller.signal);
      if(!task.controller.signal.aborted&&active===task)warmed={language,until:performance.now()+30000};
    }).catch(()=>{/* foreground Run still owns error/retry */}).finally(()=>{
      window.clearTimeout(deadline);
      if(active===task)active=undefined;
    });
  };
  const intent=(event:Event)=>{
    // Once the user reaches an actual compiler, its workspace owns
    // preparation; do not start another language from a speculative link.
    if(location.pathname.startsWith("/compiler"))return;
    const language=intendedLanguage(event.target);
    if(!language){
      if(event.type==="pointerdown")stop();
      else if(event.type==="pointerover")cancelPending();
      return;
    }
    if(!eligible())return;
    if(event.type==="pointerover"){
      if(pending?.language===language||active?.language===language)return;
      cancelPending();
      pending={language,timer:window.setTimeout(()=>begin(language),120)};
    }else begin(language);
  };
  const leave=(event:PointerEvent)=>{
    if(pending&&intendedLanguage(event.target)===pending.language&&intendedLanguage(event.relatedTarget)!==pending.language)cancelPending();
  };
  const visibility=()=>{if(document.hidden){stop();warmed=undefined;}};
  window.addEventListener("pointerover",intent,{passive:true});
  window.addEventListener("pointerout",leave,{passive:true});
  window.addEventListener("pointerdown",intent,{passive:true});
  window.addEventListener("focusin",intent,{passive:true});
  document.addEventListener("visibilitychange",visibility,{passive:true});
  const dispose=()=>{
    disposed=true;stop();scheduled=false;
    window.removeEventListener("pointerover",intent);
    window.removeEventListener("pointerout",leave);
    window.removeEventListener("pointerdown",intent);
    window.removeEventListener("focusin",intent);
    document.removeEventListener("visibilitychange",visibility);
    window.removeEventListener("pagehide",dispose);
  };
  window.addEventListener("pagehide",dispose,{once:true});
  return dispose;
}
