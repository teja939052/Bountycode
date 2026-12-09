import {motion,useReducedMotion} from 'framer-motion';
import {CheckCircle2} from 'lucide-react';
export default function LessonMilestone({title}:{title:string}){
 const reduced=useReducedMotion();
 return <motion.section role="status" initial={reduced?false:{opacity:0,y:10}} animate={{opacity:1,y:0}} transition={{duration:.35}} className="relative isolate mt-5 overflow-hidden rounded-2xl border border-emerald-200 bg-[#eef7ef] p-5 text-[#17231c] sm:flex sm:items-center sm:gap-5">
 <div className="relative mx-auto mb-3 grid h-24 w-24 shrink-0 place-items-center sm:mx-0 sm:mb-0" aria-hidden="true"><motion.div className="absolute inset-0 rounded-full border-2 border-emerald-300" initial={reduced?false:{scale:.5,opacity:1}} animate={{scale:1.15,opacity:.4}} transition={{duration:.6}}/><motion.div className="grid h-16 w-16 place-items-center rounded-full bg-[#146b43] text-white" initial={reduced?false:{scale:.65,rotate:-12}} animate={{scale:1,rotate:0}} transition={{type:'spring',stiffness:240,damping:17}}><CheckCircle2 size={36}/></motion.div></div>
 <div><p className="text-xs font-semibold uppercase tracking-widest text-emerald-800">Knowledge check saved</p><h2 className="mt-1 text-xl font-semibold">{title}</h2><p className="mt-2 text-sm text-slate-600">One more concept explored. Your independent challenge comes next; this check is not a mastery award.</p></div></motion.section>
}
