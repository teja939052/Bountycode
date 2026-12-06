import { useNavigate } from "react-router-dom";
import { motion,useReducedMotion } from "framer-motion";
import { BookOpen,Check,Shield } from "lucide-react";
import useAuthStore from "../store/authStore";

export default function Pricing(){
 const navigate=useNavigate();const {user}=useAuthStore();const reduced=useReducedMotion();
 return <main className="min-h-screen bg-[#f7faf7] px-4 py-12 text-slate-900 sm:py-20">
  <div className="mx-auto max-w-4xl">
   <header className="mx-auto max-w-2xl text-center">
    <p className="text-sm font-semibold uppercase tracking-widest text-emerald-800">BountyCode membership</p>
    <h1 className="mt-3 text-4xl font-bold tracking-tight sm:text-5xl">Start preparing at your own pace.</h1>
    <p className="mt-4 leading-relaxed text-slate-600">Explore the available preparation library now. Paid membership will open after checkout, billing and access verification are complete.</p>
   </header>
   <div className="mt-10 grid gap-5 md:grid-cols-2">
    <motion.section initial={reduced?false:{y:8}} animate={{y:0}} className="flex flex-col rounded-3xl border border-slate-200 bg-white p-7">
     <BookOpen className="text-emerald-800"/><h2 className="mt-4 text-xl font-semibold">Free access</h2><p className="mt-3 text-4xl font-bold">₹0</p>
     <div className="my-6 flex-1 space-y-3">{["Company and hybrid preparation directory","Curated reference questions and solutions","Study preferences and available released learning"].map(x=><p key={x} className="flex gap-2 text-sm text-slate-700"><Check className="shrink-0 text-emerald-800" size={17}/>{x}</p>)}</div>
     <button className="rounded-xl bg-emerald-800 px-5 py-3 font-semibold text-white hover:bg-emerald-900" onClick={()=>navigate(user?"/prepare?area=companies":"/register")}>Start free</button>
    </motion.section>
    <motion.section initial={reduced?false:{y:8}} animate={{y:0}} className="flex flex-col rounded-3xl border border-emerald-700 bg-white p-7">
     <Shield className="text-emerald-800"/><h2 className="mt-4 text-xl font-semibold">Pro · planned launch</h2><p className="mt-3 text-4xl font-bold">₹99<span className="text-base font-normal text-slate-600"> / month</span></p>
     <p className="my-6 flex-1 text-sm leading-relaxed text-slate-600">Planned India pricing, not an active payment offer. Released learning and membership features will be described when the paid plan is available.</p>
     <button disabled className="rounded-xl border border-slate-300 bg-slate-100 px-5 py-3 font-semibold text-slate-600">Paid checkout not available</button>
    </motion.section>
   </div>
   <p className="mt-6 text-center text-sm text-slate-600">No payment is collected from this page. Existing account access is unchanged.</p>
  </div>
 </main>
}
