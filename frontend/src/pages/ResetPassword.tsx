import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, LockKeyhole, ShieldCheck } from "lucide-react";
import { authApi } from "../services/api/auth";
import { getRecoveryLink, clearRecoveryLink } from "../services/recoveryLink";
const inputClass="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100";
const primaryClass="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-3 font-semibold text-white hover:bg-emerald-800 disabled:opacity-50";
const secondaryClass="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-3 font-semibold text-slate-800 hover:bg-slate-50";

export default function ResetPassword(){
  const [params]=useSearchParams();
  const owner=params.get("mode")==="owner";
  const [link]=useState(getRecoveryLink);
  const [email,setEmail]=useState(link.email),[password,setPassword]=useState(""),[confirm,setConfirm]=useState(""),[error,setError]=useState(""),[busy,setBusy]=useState(false),[done,setDone]=useState(false);
  const available=owner||!!link.token;
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();if(busy||!available||done)return;
    setError("");
    if(password!==confirm){setError("Passwords do not match.");return;}
    if(new TextEncoder().encode(password).length>72){setError("Password exceeds the supported maximum length.");return;}
    if(password.length<8||!/[0-9]/.test(password)||!/[!@#$%^&*(),.?":{}|<>]/.test(password)){setError("Use at least 8 characters, a number and a special character.");return;}
    setBusy(true);
    try{
      await authApi.resetPassword(email.trim(),owner?"":link.token,password);
      clearRecoveryLink();setPassword("");setConfirm("");setDone(true);
    }catch(e){setError(e instanceof Error?e.message:"Password reset failed.");}
    finally{setBusy(false);}
  }
  return <main className="min-h-screen bg-white px-5 py-10 text-slate-900"><div className="mx-auto flex min-h-[80vh] max-w-md flex-col justify-center">
    <Link to="/forgot-password" className="mb-8 inline-flex items-center gap-2 text-sm text-slate-600"><ArrowLeft size={16}/> Back to recovery</Link>
    <div className="mb-6 flex items-center gap-3"><div className="rounded-xl bg-emerald-50 p-3 text-emerald-700"><ShieldCheck size={27}/></div><span className="font-bold tracking-tight">BountyCode</span></div>
    <h1 className="text-3xl font-bold tracking-tight">{done?"Password updated.":"Choose a new password."}</h1>
    <p className="mt-3 text-sm leading-6 text-slate-600">{done?"All previous sessions have been revoked. Sign in again using your new password.":owner?"Enter your registered administrator email and a new password. Your Google recovery proof expires in 10 minutes.":"Choose a password that you do not use on other sites."}</p>
    {done?<a href="/login" className={primaryClass+" mt-8"}>Sign in again</a>:!available?<div className="mt-8 space-y-4"><p role="alert" className="text-sm text-red-700">This recovery link is missing or was cleared. Request a new one.</p><Link to="/forgot-password" className={primaryClass}>Request a new link</Link></div>:
      <form onSubmit={submit} className="mt-8 space-y-4">
        <label className="block space-y-2 text-sm font-medium">Registered email<input className={inputClass} type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)} readOnly={!owner&&!!link.email}/></label>
        <label className="block space-y-2 text-sm font-medium">New password<input className={inputClass} type="password" autoComplete="new-password" minLength={8} maxLength={72} required value={password} onChange={e=>setPassword(e.target.value)}/></label>
        <label className="block space-y-2 text-sm font-medium">Confirm password<input className={inputClass} type="password" autoComplete="new-password" minLength={8} maxLength={72} required value={confirm} onChange={e=>setConfirm(e.target.value)}/></label>
        <p className="text-xs text-slate-500">At least 8 characters, one number and one special character.</p>
        {error&&<p role="alert" className="text-sm text-red-700">{error}</p>}
        <button className={primaryClass} type="submit" disabled={busy}><LockKeyhole size={17}/>{busy?"Updating…":"Set new password"}</button>
      </form>}
  </div></main>;
}
