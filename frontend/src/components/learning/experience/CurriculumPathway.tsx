import {useEffect,useRef,useState,type CSSProperties} from 'react';
import {Link} from 'react-router-dom';
import {gsap} from 'gsap';
import {ArrowRight,BookOpen,CheckCircle2,ChevronRight,ClipboardCheck,Code2,MessageSquare,Target} from 'lucide-react';
import type {Tracker} from './CurriculumTracker';
import {pathwayLanes,subjectName,skillName,type Pathway} from './pathwayLayout';
import './curriculum-pathway.css';
import {curriculumStageLabels} from './curriculumSequence';
type Domain=Tracker['domains'][number];
type Skill=Domain['skills'][number];
const statuses={mastered:'Mastered',developing:'Developing',learning:'Learning',unmeasured:'Not measured'};
const releases={no_release:'No released content',completed_inventory:'Released inventory completed',available:'Released work remaining',prerequisite_blocked:'Prerequisites blocked'};
const humanGoal={placements:'Placement preparation',internships:'Internship preparation',foundations:'Coding foundations'};
export default function CurriculumPathway({tracker,pathway,deadline,nextSkillId,initialDomain,compact=false}:{tracker:Tracker;pathway:Pathway;deadline:string|null;nextSkillId?:string;initialDomain?:string;compact?:boolean}){
 const root=useRef<HTMLElement>(null);
 const inspector=useRef<HTMLElement>(null);
 const lanes=pathwayLanes(tracker.domains);
 const [selected,setSelected]=useState<string|null>(null);
 const [skill,setSkill]=useState<string|null>(null);
 const initial=tracker.domains.find(d=>d.domain===initialDomain)??tracker.domains.find(d=>d.skills.some(s=>s.skill_id===nextSkillId))??lanes[0]?.nodes[0];
 const active=tracker.domains.find(d=>d.domain===selected)??initial;
 useEffect(()=>{if(initialDomain){setSelected(initialDomain);setSkill(null)}},[initialDomain]);
 const activeSkill=active?.skills.find(s=>s.skill_id===skill);
 const choose=(d:Domain)=>{setSelected(d.domain);setSkill(null);if(window.matchMedia('(max-width:1049px)').matches)requestAnimationFrame(()=>inspector.current?.scrollIntoView({block:'nearest',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}))};
 useEffect(()=>{
   if(!root.current)return;
   const mm=gsap.matchMedia(root.current);
   mm.add('(prefers-reduced-motion: no-preference)',()=>{
      const tl=gsap.timeline({defaults:{ease:'power3.out'}});
      tl.fromTo('[data-pathway-rail]',{scaleY:0},{scaleY:1,duration:.55,transformOrigin:'top'},0)
        .fromTo('[data-pathway-track]',{x:-10,opacity:.4},{x:0,opacity:1,duration:.4,stagger:.055,clearProps:'transform,opacity'},.14)
        .fromTo('[data-pathway-end]',{y:-6,opacity:.5},{y:0,opacity:1,duration:.4,clearProps:'transform,opacity'},.35);
   });
   return()=>mm.revert();
 },[pathway.goal,tracker.domains.length]);
 return <section className="bc-pathway" ref={root} aria-label="Personalized curriculum pathway">
 <div className="bc-pathway-start"><span className="bc-pathway-anchor"><Target size={23}/></span><div><h3>{humanGoal[pathway.goal]??'Your curriculum'}</h3><p>{pathway.languages.map(subjectName).join(' + ')} · {Math.floor(pathway.weekly_minutes/60)}h {pathway.weekly_minutes%60}m/week{deadline?' · Target '+deadline:''}</p></div><Link to="/prepare?area=today" className="bc-pathway-cta">Today's plan <ArrowRight size={16}/></Link></div>
 <div className="bc-pathway-body">
  <div className="bc-pathway-tracks"><span data-pathway-rail className="bc-pathway-rail" aria-hidden="true"/>
  <p className="bc-pathway-note">Parallel strands, not fixed weeks. Foundations → Priority models → A–Z coverage. Actual daily work adapts to your evidence.</p>
  {lanes.map(lane=><section key={lane.id} className="bc-pathway-strand" data-pathway-track style={{'--bc-lane':lane.color} as CSSProperties}><div className="bc-pathway-terminal" aria-hidden="true"/><header><strong>{lane.label}</strong><span>{lane.caption}</span></header><div className="bc-pathway-nodes">{compact?<Link className="bc-pathway-node" to={['aptitude','reasoning','verbal'].includes(lane.nodes[0].domain)?'/prepare?area=practice&subject='+lane.nodes[0].domain:'/prepare?area=journey&subject='+encodeURIComponent((lane.nodes.find(n=>n.skills.some(s=>s.skill_id===nextSkillId))??lane.nodes[0]).domain)}><span className="bc-pathway-node-label"><strong>{lane.nodes.length} {lane.nodes.length===1?'subject':'subjects'}</strong><small>{lane.nodes.reduce((sum,n)=>sum+n.mastered,0)}/{lane.nodes.reduce((sum,n)=>sum+n.required,0)} mastered{lane.nodes.some(n=>n.skills.some(s=>s.skill_id===nextSkillId))?' · Next in plan':''}</small></span><ChevronRight size={15}/></Link>:lane.nodes.map(node=>{
    const current=node.skills.some(s=>s.skill_id===nextSkillId);
    return <button type="button" key={node.domain} aria-pressed={active?.domain===node.domain} className={'bc-pathway-node'+(active?.domain===node.domain?' selected':'')+(current?' current':'')} onClick={()=>choose(node)}><span className="bc-pathway-signal" aria-hidden="true" style={{'--bc-fill':(100*node.mastered/Math.max(1,node.required))+'%'} as CSSProperties}><i/></span><span className="bc-pathway-node-label"><strong>{subjectName(node.domain)}</strong><small>{node.mastered}/{node.required} mastered{current?' · Next in plan':''}</small></span><ChevronRight size={15} aria-hidden="true"/></button>
  })}</div></section>)}
  </div>
  {!compact&&active&&<aside ref={inspector} className="bc-pathway-inspector" aria-label="Selected subject details"><div className="bc-pathway-inspector-head" aria-live="polite"><span>Subject detail</span><h4>{subjectName(active.domain)}</h4><p>{active.mastered} mastered · {active.learning+active.developing} underway · {active.unmeasured} not measured</p></div>
    <div className="bc-pathway-skill-list">{[...active.skills].sort((a,b)=>(a.curriculum?.rank??Infinity)-(b.curriculum?.rank??Infinity)||a.skill_id.localeCompare(b.skill_id)).map(s=><SkillButton key={s.skill_id} data={s} expanded={activeSkill?.skill_id===s.skill_id} onClick={()=>setSkill(skill===s.skill_id?null:s.skill_id)} next={s.skill_id===nextSkillId}/>)}</div>
    {['aptitude','reasoning','verbal'].includes(active.domain)&&<Link className="bc-pathway-text-link" to={'/prepare?area=practice&subject='+active.domain}>Open subject studio <ArrowRight size={15}/></Link>}
    <Link className="bc-pathway-text-link" to={'/prepare?area=journey&subject='+encodeURIComponent(active.domain)+'#learning-activities'}>Find released lessons <ArrowRight size={15}/></Link>
  </aside>}
  {compact&&<Link to="/prepare?area=journey" className="bc-pathway-text-link">Explore the full pathway <ArrowRight size={15}/></Link>}
 </div>
 <div className="bc-pathway-end" data-pathway-end><span className="bc-pathway-anchor"><CheckCircle2 size={23}/></span><div><h3>{pathway.goal==='placements'?'Demonstrate placement competence':pathway.goal==='internships'?'Demonstrate practical competence':'Demonstrate programming competence'}</h3><p>Evidence, not automatic completion. Keep revising and repairing as needed.</p></div></div>
 <nav className="bc-pathway-actions" aria-label="Preparation destinations"><Link to="/prepare?area=assessments"><ClipboardCheck size={17}/> Independent checks</Link><Link to="/prepare?area=practice"><Code2 size={17}/> Practice library</Link><Link to="/prepare?area=progress"><BookOpen size={17}/> Evidence ledger</Link>{pathway.goal==='placements'&&<><Link to="/prepare?area=companies"><Target size={17}/> Company tracks</Link><Link to="/mock-oa"><ClipboardCheck size={17}/> Company mock setup</Link><Link to="/interview"><MessageSquare size={17}/> Interview setup</Link></>}</nav>
 </section>
}
function SkillButton({data:s,expanded,onClick,next}:{data:Skill;expanded:boolean;onClick:()=>void;next:boolean}){
 return <div className="bc-pathway-skill"><button type="button" onClick={onClick} aria-expanded={expanded}><span className={'bc-skill-mark '+s.status} aria-hidden="true"/><span><strong>{skillName(s.skill_id)}</strong><small>{statuses[s.status]}{s.curriculum?' · '+curriculumStageLabels[s.curriculum.stage]:''}{next?' · Next in plan':''}</small></span><ChevronRight size={14}/></button>
 {expanded&&<div className="bc-pathway-skill-detail"><p>{s.independent_count} distinct independent observations · {s.mastery_level===null?'Mastery not measured':'Level '+s.mastery_level+'/5'}</p>{s.curriculum&&<><p>Subject position {s.curriculum.subject_rank} · {s.curriculum.reference_records} reference records · {s.curriculum.source_company_tags} source company associations (not exam frequency)</p>{!s.curriculum.graph_defined&&<p>No explicit prerequisite graph entry yet.</p>}</>}<p>{releases[s.inventory_status]} · {s.remaining_activities} remaining</p>{s.review_due&&<p>Review due</p>}{s.repair_open&&<p>Repair open; fresh retest required</p>}{s.prerequisites.length>0&&<><strong>Prerequisites</strong><ul>{s.prerequisites.map(p=><li key={p}>{s.unmet_prerequisites.includes(p)?'Not demonstrated: ':'Demonstrated: '}{subjectName(p.split('.')[0])} / {skillName(p)}</li>)}</ul></>}<Link to={'/prepare?area=practice&skill='+encodeURIComponent(s.skill_id)}>Find released practice <ArrowRight size={14}/></Link></div>}
 </div>
}
