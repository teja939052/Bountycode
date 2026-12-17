import {useEffect,useRef,useState,type FormEvent} from "react";
import {useNavigate,useLocation} from "react-router-dom";
import Link from "../components/landing/PublicLink";
import {safeReturnTo} from "../utils/returnTo";
import { destinationAfterLogin } from "../utils/ownerRouting";
import {ArrowUpRight,ArrowRight,Eye,EyeOff,BookOpen,Code2,Target,CalendarDays} from "lucide-react";
import {BountyTriquetra} from "../components/brand/BountyTriquetra";
import useAuthStore from "../store/authStore";
import {authApi} from "../services/api/auth";
import {beginGoogleLogin,isSupabaseAuth,isSupabaseGoogle,clearSupabaseSession,signInWithPassword,signUpWithPassword,syncAppProfile} from "../services/auth/supabaseClient";
import {validateForm} from "../utils/validation";
import "./LaunchBrand.css";
import "./Fieldbook.css";
import {usePublicMotion} from "../components/landing/usePublicMotion";

export function BrandMark(){return <Link to="/" className="bc-mark bc-mark-approved" aria-label="BountyCode home"><img src="/bountycode-knot.png" width={112} height={103} alt=""/><span className="bc-approved-word" aria-hidden="true"><b>Bo</b>unty<b>Co</b>de</span></Link>}
export function useBrandMotion(dependency:unknown=null){const ref=useRef<HTMLDivElement>(null);useEffect(()=>{if(!ref.current||window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)return;const el=ref.current;el.classList.add("bc-enter-ready");return()=>el.classList.remove("bc-enter-ready")},[dependency]);return ref}
export function BrandArtwork(){return <div className="bc-art" aria-hidden="true"><svg viewBox="0 0 480 420" className="bc-art-lines"><circle cx="240" cy="210" r="166" fill="none" stroke="#fff" strokeOpacity=".7" strokeDasharray="3 8"/><circle cx="240" cy="210" r="116" fill="none" stroke="#fff" strokeOpacity=".75"/><path d="M82 108Q220 20 390 95T380 340Q180 420 90 300Z" pathLength="1" stroke="#fff" strokeWidth="2" strokeDasharray="1" fill="none" data-bc-draw=""/></svg><div className="bc-art-logo"><BountyTriquetra color="#fff" size="100%"/></div><div data-bc-orbit="" className="bc-float bc-float-a"><Code2/><strong>Think in code</strong><span>Build foundations</span></div><div data-bc-orbit="" className="bc-float bc-float-b"><CalendarDays/><strong>Your own pace</strong><span>Personalized plan</span></div><div data-bc-orbit="" className="bc-float bc-float-c"><Target/><strong>Career ready</strong><span>Practice with purpose</span></div><div data-bc-orbit="" className="bc-float bc-float-d"><BookOpen/><strong>Understand first</strong><span>Interactive learning</span></div></div>}
export default function LaunchAuth({mode}:{mode:"login"|"register"}){const register=mode==="register";const root=useRef<HTMLDivElement>(null);usePublicMotion(root,true,"auth");const nav=useNavigate();const location=useLocation();const returnTo=safeReturnTo(location.state?.returnTo);const setAuth=useAuthStore(s=>s.setAuth);const [name,setName]=useState("");const [email,setEmail]=useState("");const [password,setPassword]=useState("");const [show,setShow]=useState(false);const [busy,setBusy]=useState(false);const [googleBusy,setGoogleBusy]=useState(false);const [error,setError]=useState(()=>{const code=new URLSearchParams(window.location.search).get("oauth");return code==="existing_account"?"This email already has an account. Sign in with your existing password.":code==="unverified_email"?"Google could not verify an eligible email. Use email signup instead.":code?"Google sign-in did not complete. Please try again.":""});const [errors,setErrors]=useState<Record<string,string>>({});const [notice,setNotice]=useState("");async function submit(e:FormEvent){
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
return <div ref={root} data-public-route={mode} className={"fieldbook-auth bc-shell bc-auth fb-spectrum "+(register?"fb-register":"fb-login")}><div className="bc-auth-left"><BrandMark/><div className="bc-form-wrap"><div data-bc-enter="" className="bc-kicker"><span/> {register?"01 / CREATE ACCOUNT":"01 / SIGN IN"}</div><h1 data-bc-enter="">{register?"Create your account.":"Welcome back."}</h1><p data-bc-enter="" className="bc-muted">{register?"Start with the fundamentals. Build toward your placement goals.":"Sign in to continue your learning."}</p>{isSupabaseAuth&&!register&&<p className="fb-account-note">Already used BountyCode before the upgrade? <Link to="/register" className="fb-text-link">Create a verified sign-in</Link> with the same email. We’ll ask for your previous password once to restore your learning progress.</p>}{import.meta.env.VITE_GOOGLE_AUTH_ENABLED==="true"&&isSupabaseGoogle&&<div className="bc-google-first" data-bc-enter=""><button type="button" className="bc-google-button" disabled={busy||googleBusy} onClick={()=>{setGoogleBusy(true);setError("");void beginGoogleLogin().catch(e=>{setGoogleBusy(false);setError(e instanceof Error?e.message:"Google login unavailable")})}}><svg width="19" height="19" viewBox="0 0 48 48" aria-hidden="true"><path fill="#4285F4" d="M43.6 24.5c0-1.3-.1-2.6-.4-3.8H24v7.3h11a9.4 9.4 0 0 1-4.1 6.2v5h6.5c3.8-3.5 6.2-8.7 6.2-14.7Z"/><path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.4-4.8l-6.5-5c-1.8 1.2-4.1 1.9-6.9 1.9-5.3 0-9.8-3.6-11.4-8.5H5.9v5.2A20 20 0 0 0 24 44Z"/><path fill="#FBBC05" d="M12.6 27.6a12 12 0 0 1 0-7.2v-5.2H5.9a20 20 0 0 0 0 17.6l6.7-5.2Z"/><path fill="#EA4335" d="M24 11.9c3 0 5.7 1 7.8 3.1l5.8-5.8A19.3 19.3 0 0 0 24 4 20 20 0 0 0 5.9 15.2l6.7 5.2c1.6-4.9 6.2-8.5 11.4-8.5Z"/></svg>{googleBusy?"Connecting to Google…":"Continue with Google"}</button><div className="bc-google-divider">or use your email</div></div>}<form className="bc-form" onSubmit={submit} data-bc-enter=""><div role="alert">{error&&<p className="bc-error">{error}</p>}{notice&&<p className="text-sm font-semibold text-green-700">{notice}</p>}</div>{register&&<label>Full name<input autoComplete="name" aria-invalid={Boolean(errors.name)} required value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/>{errors.name&&<small>{errors.name}</small>}</label>}<label>Email address<input type="email" autoComplete="email" aria-invalid={Boolean(errors.email)} required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@college.edu"/>{errors.email&&<small>{errors.email}</small>}</label><label>Password<div className="bc-password"><input type={show?"text":"password"} autoComplete={register?"new-password":"current-password"} aria-invalid={Boolean(errors.password)} required minLength={register?8:undefined} value={password} onChange={e=>setPassword(e.target.value)} placeholder={register?"At least 8 characters":"Your password"}/><button type="button" aria-label={show?"Hide password":"Show password"} aria-pressed={show} onClick={()=>setShow(!show)}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>{errors.password&&<small>{errors.password}</small>}</label>{!register&&<Link className="bc-forgot" to="/forgot-password">Forgot password?</Link>}<button className="bc-primary" disabled={busy||googleBusy} type="submit">{busy?"Please wait…":register?"Create my account":"Sign in"}<ArrowRight size={19}/></button></form><p className="bc-switch" data-bc-enter="">{register?"Already have an account?":"New to BountyCode?"} <Link to={register?"/login":"/register"} state={{returnTo}}>{register?"Sign in":"Create an account"}</Link></p>{register&&<p className="bc-legal">By signing up, you agree to our <Link to="/terms">terms</Link> and <Link to="/privacy">privacy policy</Link>.</p>}</div><span className="bc-legal">BountyCode · Engineering starts with understanding.</span></div><aside className="bc-auth-right" aria-label="The BountyCode method"><div className="fb-auth-top"><span>THE ENGINEER'S FIELDBOOK</span><span>{register?"01 / BEGIN":"02 / CONTINUE"}</span></div><div className="fb-auth-plate"><div className="fb-auth-fold" aria-hidden="true"><i/><i/><i/></div><svg viewBox="0 0 430 320" role="img" aria-label="An illustrated sequence of a problem becoming a solution"><path d="M26 76H404M26 154H404M26 232H404" stroke="#b4c6ff" strokeWidth="1" strokeDasharray="3 6"/><g fill="none" stroke="#ffffff" strokeWidth="2"><path d="M45 42H132V120H45Z"/><path d="M172 42H259V120H172Z"/><path d="M299 42H386V120H299Z"/><path className="fb-auth-trace" pathLength="1" d="M132 81H172M259 81H299"/><path d="M159 75L172 81L159 87M286 75L299 81L286 87"/></g><g fill="#ffffff" fontFamily="monospace" fontSize="26" textAnchor="middle"><text x="88" y="89">?</text><text x="215" y="89">{'{ }'}</text><text x="342" y="89">✓</text></g><g fill="#ffffff" fontFamily="monospace" fontSize="11" textAnchor="middle"><text x="88" y="139">QUESTION</text><text x="215" y="139">REASON</text><text x="342" y="139">SOLVE</text></g><path d="M88 165V193H342V165" fill="none" stroke="#ffffff" strokeWidth="1.5"/><path className="fb-auth-trace fb-auth-trace-last" pathLength="1" d="M215 193V244" fill="none" stroke="#ffffff" strokeWidth="1.5"/><rect x="145" y="244" width="140" height="42" fill="#ffffff"/><text x="215" y="269" textAnchor="middle" fill="#223ca1" fontFamily="monospace" fontSize="13">UNDERSTAND</text></svg></div><div><h2>Think it through.<br/><em>Make it yours.</em></h2><p>Programming. Problem solving. Placement preparation. One step at a time.</p></div><div className="fb-auth-top"><span>01 — UNDERSTAND</span><span>02 — APPLY</span></div></aside></div>}
