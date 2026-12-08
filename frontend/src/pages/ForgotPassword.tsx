import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, Mail, ShieldCheck } from "lucide-react";
import { authApi } from "../services/api/auth";
const inputClass="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100";
const primaryClass="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-3 font-semibold text-white hover:bg-emerald-800 disabled:opacity-50";
const secondaryClass="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-3 font-semibold text-slate-800 hover:bg-slate-50";

export default function ForgotPassword(){
  const [params]=useSearchParams();
  const [email,setEmail]=useState(""),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[error,setError]=useState(params.has("recovery")?"Google recovery could not be verified. Select the correct account and try again.":"");
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();if(busy)return;
    setBusy(true);setMessage("");setError("");
    try{const result=await authApi.forgotPassword(email.trim());setMessage(result.message);}
    catch(e){setError(e instanceof Error?e.message:"Recovery unavailable. Try again later.");}
    finally{setBusy(false);}
  }
  return <main className="min-h-screen bg-white px-5 py-10 text-slate-900">
    <div className="mx-auto flex min-h-[80vh] max-w-md flex-col justify-center">
      <Link to="/login" className="mb-8 inline-flex items-center gap-2 text-sm text-slate-600"><ArrowLeft size={16}/> Back to sign in</Link>
      <div className="mb-6 flex items-center gap-3"><div className="rounded-xl bg-emerald-50 p-3 text-emerald-700"><ShieldCheck size={27}/></div><span className="font-bold tracking-tight">BountyCode</span></div>
      <h1 className="text-3xl font-bold tracking-tight">Recover your account.</h1>
      <p className="mt-3 text-sm leading-6 text-slate-600">Reset your password without losing your progress. Recovery links expire after 15 minutes.</p>
      <form className="mt-8 space-y-4" onSubmit={submit}>
        <label className="block space-y-2 text-sm font-medium">Registered email<input className={inputClass} type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@college.edu"/></label>
        <button className={primaryClass} type="submit" disabled={busy}><Mail size={18}/>{busy?"Requesting…":"Send reset link"}</button>
      </form>
      {message&&<p role="status" className="mt-4 rounded-xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-800">{message}</p>}
      {error&&<p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
      <div className="my-7 border-t border-slate-200"/>
      <a className={secondaryClass} href="/api/v1/auth/google/recover-owner"><ShieldCheck size={18}/> Recover owner account with Google</a>
      <p className="mt-3 text-xs leading-5 text-slate-500">This option is restricted to the configured administrator. Google must verify the exact registered Gmail address. It cannot create an administrator account.</p>
    </div>
  </main>;
}
