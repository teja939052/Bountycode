import {useEffect,useState} from "react";
import {Navigate,useLocation} from "react-router-dom";
import {returnState} from "../utils/returnTo";
import Spinner from "./ui/Spinner";
import useAuthStore from "../store/authStore";
import {requestWithRetry} from "../services/api/request.ts";
import type {ReactNode} from "react";
export default function OnboardingGuard({children}:{children?:ReactNode}){
 const userId=useAuthStore(s=>s.user?.id);
 // Reset all asynchronous profile decisions on identity changes.
 return <IdentityGuard key={userId??"signed-out"} userId={userId}>{children}</IdentityGuard>;
}
function IdentityGuard({children,userId}:{children?:ReactNode;userId?:string}){
 const location=useLocation();
 const serverCompleted=useAuthStore(s=>s.user?.onboarding_completed===true);
 const [status,setStatus]=useState<"loading"|"completed"|"required"|"error">("loading");
 const [retry,setRetry]=useState(0);
 useEffect(()=>{
  if(!userId){setStatus("loading");return;}
  if(serverCompleted){setStatus("completed");return;}
  const controller=new AbortController();
  setStatus("loading");
  requestWithRetry<{completed:boolean}>("/api/v1/auth/onboarding-status",{signal:controller.signal})
   .then(data=>{if(!controller.signal.aborted)setStatus(data.completed===true?"completed":data.completed===false?"required":"error")})
   .catch(()=>{if(!controller.signal.aborted)setStatus("error")});
  return()=>controller.abort();
 },[retry,userId,serverCompleted]);
 if(!userId)return <Navigate to="/login" replace state={returnState(location)}/>;
 if(serverCompleted)return children;
 if(status==="loading")return <div className="min-h-screen flex items-center justify-center"><Spinner size="lg"/></div>;
 if(status==="required")return <Navigate to="/onboarding" replace state={returnState(location)}/>;
 if(status==="error")return <div role="alert" className="mx-auto max-w-lg p-8 text-center"><h1 className="text-xl font-bold">Could not load your learning profile</h1><p className="mt-2 text-slate-600">Check your connection and try again. Your saved preferences are not changed.</p><button onClick={()=>setRetry(n=>n+1)} className="mt-5 rounded-xl bg-blue-700 px-5 py-3 text-white">Try again</button></div>;
 return children;
}
