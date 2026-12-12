import {useLayoutEffect,useRef,useState,type FormEvent} from "react";
import {Link,useNavigate,useLocation} from "react-router-dom";
import {safeReturnTo} from "../utils/returnTo";
import { destinationAfterLogin } from "../utils/ownerRouting";
import {gsap} from "gsap";
import {ArrowRight,Eye,EyeOff} from "lucide-react";
import {BrandIdentity} from "../components/brand/BrandIdentity";
import {MemoryTheatre} from "../components/landing/MemoryTheatre";
import useAuthStore from "../store/authStore";
import {authApi} from "../services/api/auth";
import {beginGoogleLogin,isSupabaseAuth,isSupabaseGoogle,clearSupabaseSession,signInWithPassword,signUpWithPassword,syncAppProfile} from "../services/auth/supabaseClient";
import {validateForm} from "../utils/validation";
import "./LaunchBrand.css";

export function BrandMark(){return <BrandIdentity/>}
export function useBrandMotion(dependency:unknown=null){
 const ref=useRef<HTMLDivElement>(null);
 useLayoutEffect(()=>{
  if(!window.matchMedia)return;
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    gsap.timeline({defaults:{ease:"power3.out"}})
      .fromTo(".bc-auth-right",{clipPath:"inset(0 0 0 6%)",opacity:.6},{clipPath:"inset(0 0 0 0%)",opacity:1,duration:.75,clearProps:"clipPath,opacity"})
      .fromTo("[data-bc-enter]",{y:15,opacity:.55},{y:0,opacity:1,duration:.48,stagger:.065,clearProps:"transform,opacity"},"<.12");

   },ref);
   return()=>ctx.revert();
  });
  return()=>mm.revert();
 },[dependency]);
 return ref;
}
export function BrandArtwork(){return <MemoryTheatre compact/>}
export default function LaunchAuth({mode}:{mode:"login"|"register"}){const register=mode==="register";const root=useBrandMotion(mode);const nav=useNavigate();const location=useLocation();const returnTo=safeReturnTo(location.state?.returnTo);const setAuth=useAuthStore(s=>s.setAuth);const [name,setName]=useState("");const [email,setEmail]=useState("");const [password,setPassword]=useState("");const [show,setShow]=useState(false);const [busy,setBusy]=useState(false);const [googleBusy,setGoogleBusy]=useState(false);const [error,setError]=useState(()=>{const code=new URLSearchParams(window.location.search).get("oauth");return code==="existing_account"?"This email already has an account. Sign in with your existing password.":code==="unverified_email"?"Google could not verify an eligible email. Use email signup instead.":code?"Google sign-in did not complete. Please try again.":""});const [errors,setErrors]=useState<Record<string,string>>({});const [notice,setNotice]=useState("");async function submit(e:FormEvent){
 e.preventDefault();
 if(busy||googleBusy)return;
 setError("");setNotice("");
 const validation=validateForm([
   ...(register?[{name:"name",value:name,rules:[{type:"required" as const,message:"Name is required"}]}]:[]),
   {name:"email",value:email,rules:[{type:"required" as const,message:"Email is required"},{type:"email" as const}]},
   {name:"password",value:password,rules:register?[{type:"required" as const,message:"Password is required"},{type:"minLength" as const,value:8},{type:"password" as const}]:[{type:"required" as const,message:"Password is required"}]}
 ]);
 setErrors(validation||{});
 if(validation)return;
 setBusy(true);
 try {
   if(isSupabaseAuth){
     if(register){
       const result=await signUpWithPassword(email.trim(),password,name.trim());
       if(!result.hasSession){
         setNotice("Check your inbox for a verification link. Then come back to sign in.");
         return;
       }
     }else{
       await signInWithPassword(email.trim(),password);
     }
     try{
       const result=await syncAppProfile();
       setAuth(result.user,result.token);
       nav(destinationAfterLogin(result.user, location.state?.returnTo, register), {replace:true});
     }catch(err){
       if((err as Error).message==="LEGACY_CLAIM_REQUIRED"){
         nav("/auth/link-account",{replace:true});
         return;
       }
       throw err;
     }
   }else{
     const data=register?await authApi.register(email.trim(),password,name.trim()):await authApi.login(email.trim(),password);
    if (isSupabaseGoogle) clearSupabaseSession();
     setAuth(data.user,data.token);
     nav(destinationAfterLogin(data.user, location.state?.returnTo, register), {replace:true});
   }
 }catch(e){
   setError(e instanceof Error?e.message:"Unable to authenticate. Try again.");
 }finally{setBusy(false)}
}
return <div ref={root} className="bc-shell bc-auth"><div className="bc-auth-left"><BrandMark/><div className="bc-form-wrap"><div data-bc-enter="" className="bc-kicker"><span/> {register?"CREATE YOUR ACCOUNT":"STUDENT WORKSPACE"}</div><h1 data-bc-enter="">{register?"Your learning starts here.":"Welcome back."}</h1><p data-bc-enter="" className="bc-muted">{register?"Learn concepts, practise independently and prepare for placements.":"Sign in to continue your learning plan."}</p>{isSupabaseAuth&&!register&&<p className="mt-3 rounded-xl border border-emerald-100 bg-emerald-50 p-3 text-sm text-slate-700">Already used BountyCode before the upgrade? <Link to="/register" className="font-semibold text-emerald-700 underline">Create a verified sign-in</Link> with the same email. We’ll ask for your previous password once to restore your learning progress.</p>}{import.meta.env.VITE_GOOGLE_AUTH_ENABLED==="true"&&isSupabaseGoogle&&<div className="bc-google-wrap" data-bc-enter=""><button type="button" disabled={busy||googleBusy} onClick={()=>{setGoogleBusy(true);setError("");void beginGoogleLogin().catch(e=>{setGoogleBusy(false);setError(e instanceof Error?e.message:"Google login unavailable")})}} className="bc-google"><svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true"><path fill="#4285F4" d="M43.6 24.5c0-1.3-.1-2.6-.4-3.8H24v7.3h11a9.4 9.4 0 0 1-4.1 6.2v5h6.5c3.8-3.5 6.2-8.7 6.2-14.7Z"/><path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.4-4.8l-6.5-5c-1.8 1.2-4.1 1.9-6.9 1.9-5.3 0-9.8-3.6-11.4-8.5H5.9v5.2A20 20 0 0 0 24 44Z"/><path fill="#FBBC05" d="M12.6 27.6a12 12 0 0 1 0-7.2v-5.2H5.9a20 20 0 0 0 0 17.6l6.7-5.2Z"/><path fill="#EA4335" d="M24 11.9c3 0 5.7 1 7.8 3.1l5.8-5.8A19.3 19.3 0 0 0 24 4 20 20 0 0 0 5.9 15.2l6.7 5.2c1.6-4.9 6.1-8.5 11.4-8.5Z"/></svg>{googleBusy?"Connecting to Google…":"Continue with Google"}</button><div className="bc-auth-divider"><span>or use your email</span></div></div>}<form className="bc-form" onSubmit={submit} data-bc-enter=""><div role="alert">{error&&<p className="bc-error">{error}</p>}{notice&&<p className="text-sm font-semibold text-green-700">{notice}</p>}</div>{register&&<label>Full name<input autoComplete="name" required value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/>{errors.name&&<small>{errors.name}</small>}</label>}<label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@college.edu"/>{errors.email&&<small>{errors.email}</small>}</label><label>Password<div className="bc-password"><input type={show?"text":"password"} autoComplete={register?"new-password":"current-password"} required minLength={register?8:undefined} value={password} onChange={e=>setPassword(e.target.value)} placeholder={register?"At least 8 characters":"Your password"}/><button type="button" aria-label={show?"Hide password":"Show password"} onClick={()=>setShow(!show)}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>{errors.password&&<small>{errors.password}</small>}</label>{!register&&<Link className="bc-forgot" to="/forgot-password">Forgot password?</Link>}<button className="bc-primary" disabled={busy||googleBusy} type="submit">{busy?"Please wait…":register?"Create my account":"Sign in"}<ArrowRight size={19}/></button></form><p className="bc-switch" data-bc-enter="">{register?"Already have an account?":"New to BountyCode?"} <Link to={register?"/login":"/register"} state={{returnTo}}>{register?"Sign in":"Create an account"}</Link></p>{register&&<p className="bc-legal">By signing up, you agree to our <Link to="/terms">terms</Link> and <Link to="/privacy">privacy policy</Link>.</p>}</div><span className="bc-legal">Built for the next generation of engineers.</span></div><aside className="bc-auth-right bc-auth-theatre"><div className="bc-kicker"><span/> LEARN BY DOING</div><h2>Don’t memorize.<br/><em>Understand.</em></h2><BrandArtwork/><p>Try a real learning interaction before you sign in.</p></aside></div>}
