import {Link} from "react-router-dom";
import {capabilityBinding} from "./teachingCapabilityRegistry";

/** The existing server runtime saves teaching-step progress; exploration
 * inputs and replay position are not persisted by this entry point. */
export default function WindowResumeLink({lessonId,skillId}:{lessonId:string;skillId?:string}){
 if(!["dsa.sliding_window","dsa.fixed_sliding_window"].includes(skillId??"") || !capabilityBinding(lessonId)) return null;
 return <aside aria-label="Saved teaching progress" className="mb-4 rounded-xl border border-[#b9cce2] bg-[#eef5fc] p-4 text-[#1f3654]">
  <h3 className="font-semibold">Continue with saved teaching steps</h3>
  <p className="mt-1 text-sm">The guided lesson saves your teaching step. Experiment inputs and replay position reset when you leave.</p>
  <Link className="mt-3 inline-block rounded-lg bg-[#244e77] px-4 py-3 text-sm font-semibold text-white" to={"/lab/"+encodeURIComponent(lessonId)}>Open guided lesson</Link>
 </aside>;
}
