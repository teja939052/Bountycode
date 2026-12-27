import {useEffect,useState} from "react";
import useOnline from "../hooks/useOnline";
import {isPushSupported,requestPushPermission,subscribeToPush,getStoredSubscription} from "../services/pushNotifications";
type InstallPrompt=Event&{prompt:()=>Promise<void>;userChoice:Promise<{outcome:string}>};
export default function PwaSetup(){
 const online=useOnline(),[prompt,setPrompt]=useState<InstallPrompt|null>(null);
 const [installed,setInstalled]=useState(false),[busy,setBusy]=useState(false),[note,setNote]=useState("");
 const [subscribed,setSubscribed]=useState(()=>Boolean(getStoredSubscription()));
 useEffect(()=>{
  setInstalled(window.matchMedia("(display-mode: standalone)").matches);
  const available=(e:Event)=>{e.preventDefault();setPrompt(e as InstallPrompt)};
  const complete=()=>{setInstalled(true);setPrompt(null)};
  window.addEventListener("beforeinstallprompt",available);window.addEventListener("appinstalled",complete);
  return()=>{window.removeEventListener("beforeinstallprompt",available);window.removeEventListener("appinstalled",complete)};
 },[]);
 async function install(){if(!prompt)return;try{await prompt.prompt();const choice=await prompt.userChoice;setInstalled(choice.outcome==="accepted")}catch{setNote("Use your browser install menu.")}finally{setPrompt(null)}}
 async function notifications(){
  setBusy(true);setNote("");
  try{const permission=await requestPushPermission();if(permission!=="granted"){setNote("Notification permission was not granted.");return}
   const result=await subscribeToPush();setSubscribed(Boolean(result));setNote(result?"Notifications enabled.":"Notification subscription unavailable.");
  }catch{setNote("Notifications unavailable. Try again later.")}finally{setBusy(false)}
 }
 return <main className="mx-auto max-w-2xl space-y-5 px-4 py-8 text-text-primary">
  <header><h1 className="text-3xl font-semibold">App and connection</h1><p className="mt-2 text-sm text-text-secondary">Install BountyCode and manage optional notifications.</p></header>
  <section className="rounded-xl border p-4"><h2 className="font-semibold">Connection: {online?"Online":"Offline"}</h2><p className="mt-2 text-sm">Approved public learning assets may be cached on this device. Opening new content requires a fresh release manifest; assessments, progress and account data require the server.</p></section>
  <section className="space-y-3 rounded-xl border p-4"><h2 className="font-semibold">Install the app</h2>{installed?<p>Installed</p>:prompt?<button className="rounded-lg border px-4 py-3" onClick={()=>void install()}>Install BountyCode</button>:<p className="text-sm">Use Add to Home Screen or Install app in your browser menu, when available.</p>}</section>
  <section className="space-y-3 rounded-xl border p-4"><h2 className="font-semibold">Notifications</h2><p className="text-sm">Optional and independent of content caching.</p><button disabled={busy||subscribed||!isPushSupported()||!online} className="rounded-lg border px-4 py-3 disabled:opacity-50" onClick={()=>void notifications()}>{subscribed?"Subscribed":busy?"Connecting…":"Enable notifications"}</button>{note&&<p role="status" className="text-sm">{note}</p>}</section>
 </main>;
}
