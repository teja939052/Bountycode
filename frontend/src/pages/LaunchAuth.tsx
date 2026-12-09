import {useLayoutEffect,useRef,useState,type FormEvent} from "react";
import {Link,useNavigate,useLocation} from "react-router-dom";
import {safeReturnTo} from "../utils/returnTo";
import { destinationAfterLogin } from "../utils/ownerRouting";
import {gsap} from "gsap";
import {ArrowUpRight,ArrowRight,Eye,EyeOff,BookOpen,Code2,Target,CalendarDays} from "lucide-react";
import {BountyTriquetra} from "../components/brand/BountyTriquetra";
import useAuthStore from "../store/authStore";
import {authApi} from "../services/api/auth";
import {beginGoogleLogin,isSupabaseAuth,signInWithPassword,signUpWithPassword,syncAppProfile} from "../services/auth/supabaseClient";
import {validateForm} from "../utils/validation";
import "./LaunchBrand.css";

export function BrandMark(){return <Link to="/" className="bc-mark"><BountyTriquetra size={36} color="#175bdb" title="BountyCode logo"/><span>bounty<span>code</span><i>.</i></span></Link>}
export function useBrandMotion(dependency:unknown=null){const ref=useRef<HTMLDivElement>(null);useLayoutEffect(()=>{const mm=gsap.matchMedia();mm.add("(prefers-reduced-motion: no-preference)",()=>{const ctx=gsap.context(()=>{gsap.fromTo("[data-bc-enter]",{y:18,opacity:0},{y:0,opacity:1,duration:.55,stagger:.07,ease:"power3.out",clearProps:"transform,opacity"});gsap.to("[data-bc-orbit]",{y:-9,rotation:2,duration:2.7,repeat:-1,yoyo:true,ease:"sine.inOut",stagger:.22});gsap.fromTo("[data-bc-draw]",{strokeDashoffset:1},{strokeDashoffset:0,duration:1.25,ease:"power2.out"});},ref);return()=>ctx.revert()});return()=>mm.revert()},[dependency]);return ref}
export function BrandArtwork(){return <div className="bc-art" aria-hidden="true"><svg viewBox="0 0 480 420" className="bc-art-lines"><circle cx="240" cy="210" r="166" fill="none" stroke="#fff" strokeOpacity=".7" strokeDasharray="3 8"/><circle cx="240" cy="210" r="116" fill="none" stroke="#fff" strokeOpacity=".75"/><path d="M82 108Q220 20 390 95T380 340Q180 420 90 300Z" pathLength="1" stroke="#fff" strokeWidth="2" strokeDasharray="1" fill="none" data-bc-draw=""/></svg><div className="bc-art-logo"><BountyTriquetra color="#fff" size="100%"/></div><div data-bc-orbit="" className="bc-float bc-float-a"><Code2/><strong>Think in code</strong><span>Build foundations</span></div><div data-bc-orbit="" className="bc-float bc-float-b"><CalendarDays/><strong>Your own pace</strong><span>Personalized plan</span></div><div data-bc-orbit="" className="bc-float bc-float-c"><Target/><strong>Career ready</strong><span>Practice with purpose</span></div><div data-bc-orbit="" className="bc-float bc-float-d"><BookOpen/><strong>Understand first</strong><span>Interactive learning</span></div></div>}
export default function LaunchAuth({mode}:{mode:"login"|"register"}){const register=mode==="register";const root=useBrandMotion(mode);const nav=useNavigate();const location=useLocation();const returnTo=safeReturnTo(location.state?.returnTo);const setAuth=useAuthStore(s=>s.setAuth);const [name,setName]=useState("");const [email,setEmail]=useState("");const [password,setPassword]=useState("");const [show,setShow]=useState(false);const [busy,setBusy]=useState(false);const [error,setError]=useState(()=>{const code=new URLSearchParams(window.location.search).get("oauth");return code==="existing_account"?"This email already has an account. Sign in with your existing password.":code==="unverified_email"?"Google could not verify an eligible email. Use email signup instead.":code?"Google sign-in did not complete. Please try again.":""});const [errors,setErrors]=useState<Record<string,string>>({});const [notice,setNotice]=useState("");async function submit(e:FormEvent){
 e.preventDefault();
 if(busy)return;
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
     setAuth(data.user,data.token);
     nav(destinationAfterLogin(data.user, location.state?.returnTo, register), {replace:true});
   }
 }catch(e){
   setError(e instanceof Error?e.message:"Unable to authenticate. Try again.");
 }finally{setBusy(false)}
}
return <div ref={root} className="bc-shell bc-auth"><div className="bc-auth-left"><BrandMark/><div className="bc-form-wrap"><div data-bc-enter="" className="bc-kicker"><span/> {register?"THE FIRST STEP":"GOOD TO SEE YOU"}</div><h1 data-bc-enter="">{register?"Start something great.":"Pick up where you left off."}</h1><p data-bc-enter="" className="bc-muted">{register?"Create your account and build a learning path that fits your degree.":"Your learning journey is waiting for you."}</p>{isSupabaseAuth&&!register&&<p className="mt-3 rounded-xl border border-emerald-100 bg-emerald-50 p-3 text-sm text-slate-700">Already used BountyCode before the upgrade? <Link to="/register" className="font-semibold text-emerald-700 underline">Create a verified sign-in</Link> with the same email. We’ll ask for your previous password once to restore your learning progress.</p>}<form className="bc-form" onSubmit={submit} data-bc-enter=""><div role="alert">{error&&<p className="bc-error">{error}</p>}{notice&&<p className="text-sm font-semibold text-green-700">{notice}</p>}</div>{register&&<label>Full name<input autoComplete="name" required value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/>{errors.name&&<small>{errors.name}</small>}</label>}<label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@college.edu"/>{errors.email&&<small>{errors.email}</small>}</label><label>Password<div className="bc-password"><input type={show?"text":"password"} autoComplete={register?"new-password":"current-password"} required minLength={register?8:undefined} value={password} onChange={e=>setPassword(e.target.value)} placeholder={register?"At least 8 characters":"Your password"}/><button type="button" aria-label={show?"Hide password":"Show password"} onClick={()=>setShow(!show)}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>{errors.password&&<small>{errors.password}</small>}</label>{!register&&<Link className="bc-forgot" to="/forgot-password">Forgot password?</Link>}<button className="bc-primary" disabled={busy} type="submit">{busy?"Please wait…":register?"Create my account":"Sign in"}<ArrowRight size={19}/></button></form>{import.meta.env.VITE_GOOGLE_AUTH_ENABLED==="true"&&(isSupabaseAuth?<button type="button" onClick={()=>void beginGoogleLogin().catch(e=>setError(e instanceof Error?e.message:"Google login unavailable"))} className="bc-primary" style={{background:"white",color:"#18304a",border:"1px solid #dce3ec",justifyContent:"center",marginTop:12}}>Continue with Google</button>:<a href="/api/v1/auth/google" className="bc-primary" style={{background:"white",color:"#18304a",border:"1px solid #dce3ec",textDecoration:"none",justifyContent:"center",marginTop:12}}>Continue with Google</a>)}<p className="bc-switch" data-bc-enter="">{register?"Already have an account?":"New to BountyCode?"} <Link to={register?"/login":"/register"} state={{returnTo}}>{register?"Sign in":"Create an account"}</Link></p>{register&&<p className="bc-legal">By signing up, you agree to our <Link to="/terms">terms</Link> and <Link to="/privacy">privacy policy</Link>.</p>}</div><span className="bc-legal">Built for the next generation of engineers.</span></div><aside className="bc-auth-right"><div className="bc-kicker"><span/> THE LEARNING JOURNEY</div><h2>Small steps.<br/>Real progress.</h2><BrandArtwork/><p>From your first line of code to your first career opportunity.</p><ArrowUpRight className="bc-corner"/></aside></div>}
