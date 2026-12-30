const StudyHorizonCard=lazy(()=>import('../components/learning/experience/StudyHorizonCard'));
import {ConsistencyPanel,type Consistency} from '../components/learning/experience/ConsistencyPanel';
const RewardHud=lazy(()=>import('../components/learning/experience/RewardHud'));
import {lazy,Suspense,useCallback,useEffect,useState,useRef,type FormEvent} from "react";
import {Link,useNavigate} from "react-router-dom";
import {ArrowRight,ArrowUpRight,BookOpen,BookOpenCheck,CalendarDays,CheckCircle2,Clock,Target,RefreshCw,Layers,LayoutDashboard,Code2,Building2,ClipboardCheck,BarChart3,Settings2,LogOut,ChevronDown,Menu,X,Play,Flame} from "lucide-react";
import {BountyTriquetra} from "../components/brand/BountyTriquetra";
import GuideCreature from "../components/learning/GuideCreature";
import useAuthStore from "../store/authStore";
import {requestWithRetry as request} from "../services/api/request";
import type {StudyProfile} from "../components/learning/experience/contracts";
import {missionDestination,planEmptyMessage,type DailyPlan} from "../components/learning/PreparationWorkspace";
import {displayTopic,loadTopicLabels,type TopicLabels} from "../services/topicIndex";
import "./DashboardOverview.css";
import "./StudentExperienceRedesign.css";
type Activity=Consistency;
type Evidence={skills:{skill_id:string;distinct_questions:number;mastery_level:unknown;status?:string}[];reviews_due:number|null;independent_attempts:number|null};
type StudentState={
 contract_version:string;
 resume:{session_id:string;lesson_id:string;current_step_index:number;updated_at:string|null}|null;
 evidence:{independent:{retention_checks:number|null;transfer_checks:number|null}};
 misconceptions:{misconception_id:string;name:string|null;observations:number}[];
 repairs:{open:number;completed:number};
 revisions:{due_count:number;next_due_at:string|null};
 pace:{window_days:number;attempts:number;previous_window_attempts:number;trend:"up"|"down"|"flat";minutes:number|null};
 readiness:{score:number|null;status:string;evidence_coverage:number};
 integrity:{server_authoritative:boolean};
};
type Data={today:DailyPlan;week:{days:DailyPlan[]};preferences:StudyProfile;activity:Activity;evidence:Evidence;state:StudentState};
type Result<T>={status:"loading"|"error"|"ready";data?:T;error?:string};
type Snapshot={[K in keyof Data]:Result<Data[K]>};
const blank:Snapshot={today:{status:"loading"},week:{status:"loading"},preferences:{status:"loading"},activity:{status:"loading"},evidence:{status:"loading"},state:{status:"loading"}};
const endpoints={today:"/api/v1/study/today",week:"/api/v1/study/week",preferences:"/api/v1/study/preferences",activity:"/api/v1/study/activity-summary",evidence:"/api/v1/study/evidence",state:"/api/v1/personal-dashboard/overview"} as const;
function validate(key:keyof Data,value:any){if(!value||typeof value!=="object")throw Error("Invalid response");if(key==="today"&&(!Array.isArray(value.missions)||!Array.isArray(value.targets)||!Number.isInteger(value.revision)))throw Error("Invalid daily plan");if(key==="week"&&!Array.isArray(value.days))throw Error("Invalid weekly forecast");if(key==="preferences"&&!Array.isArray(value.weekday_minutes))throw Error("Invalid preferences");if(key==="activity"&&(!Array.isArray(value.calendar)||!Array.isArray(value.consistency_badges)))throw Error("Invalid activity summary");if(key==="evidence"&&!Array.isArray(value.skills))throw Error("Invalid evidence");if(key==="state"&&(!Array.isArray(value.misconceptions)||!value.evidence?.independent||!value.revisions||!value.readiness||!value.pace||value.integrity?.server_authoritative!==true))throw Error("Invalid student state");return value}
const duration=(n:number)=>n>=60?Math.floor(n/60)+"h"+(n%60?" "+n%60+"m":""):n+"m";
function Status({result}:{result:Result<unknown>}){return result.status==="loading"?<p role="status" className="db-muted">Loading live data…</p>:result.status==="error"?<p role="alert" className="db-muted">{result.error||"Could not load this section."} Refresh to retry.</p>:null}
const navigation=[{label:"Today",to:"/dashboard",icon:LayoutDashboard},{label:"Journey",to:"/prepare?area=journey",icon:BookOpen},{label:"Practice",to:"/prepare?area=practice",icon:Code2},{label:"Revision",to:"/mistake-notebook",icon:BookOpenCheck},{label:"Placements",to:"/prepare?area=companies",icon:Building2},{label:"Progress",to:"/prepare?area=progress",icon:BarChart3}];
function DeskNav({open,onClose}:{open:boolean;onClose:()=>void}){
 const user=useAuthStore(s=>s.user),logout=useAuthStore(s=>s.logout),navigate=useNavigate();
 const [signingOut,setSigningOut]=useState(false);
 async function leave(){setSigningOut(true);try{await logout();navigate("/login",{replace:true})}finally{setSigningOut(false)}}
 return <aside className={"db-nav "+(open?"db-nav-open":"")} aria-label="Dashboard navigation"><div className="db-brand"><BountyTriquetra size={38} color="#146b43"/><span>bounty<strong>code</strong><i>.</i><small>PLACEMENT STUDIO</small></span><button className="db-mobile-close" aria-label="Close menu" onClick={onClose}><X size={20}/></button></div>
 <nav>{navigation.map(({label,to,icon:Icon},i)=><div key={to}>{(i===0)&&<p className="db-nav-label">{"WORKSPACE"}</p>}<Link to={to} onClick={onClose} aria-current={i===0?"page":undefined} className={i===0?"db-nav-current":""}><Icon size={19} strokeWidth={1.7}/><span>{label}</span>{i===0&&<span className="db-nav-dot"/>}</Link></div>)}</nav>
 <div className="db-nav-bottom"><Link to="/gamification" className="db-demo-link"><span>Achievements & rewards</span><Flame size={16}/></Link><Link to="/prepare?area=profile" className="db-demo-link"><span>Study preferences</span><Settings2 size={16}/><small>Language, targets and routine</small></Link><div className="db-user"><span className="db-avatar">{user?.name?.trim().slice(0,1).toUpperCase()||"S"}</span><span><strong>{user?.name||"Student"}</strong><small>{user?.plan?user.plan+" plan":"Student workspace"}</small></span><button aria-label="Sign out" title="Sign out" disabled={signingOut} onClick={()=>void leave()}><LogOut size={18}/></button></div></div></aside>
}
function OrbitArt(){return <svg className="db-orbit" viewBox="0 0 300 230" aria-hidden="true"><defs><pattern id="desk-dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#b4c4ca"/></pattern></defs><rect x="0" width="300" height="230" fill="url(#desk-dots)" opacity=".35"/><circle cx="178" cy="115" r="83" fill="none" stroke="#b2c6c7" strokeDasharray="2 7"/><circle cx="178" cy="115" r="58" fill="none" stroke="#b2c6c7"/><path d="M35 180C92 180 98 68 178 115S257 165 284 40" stroke="#d4a35d" strokeWidth="2" fill="none"/><g transform="translate(178 115)"><path d="M0-32L28 16H-28Z" fill="#e4e9e3" stroke="#54776d" strokeWidth="2"/><circle r="6" fill="#263f50"/></g><circle cx="96" cy="137" r="7" fill="#e3b673" stroke="white" strokeWidth="3"/><circle cx="245" cy="128" r="8" fill="#709b91" stroke="white" strokeWidth="3"/><circle cx="278" cy="64" r="5" fill="#263f50"/></svg>}
function AllocationRing({plan}:{plan:DailyPlan}){
 const total=Math.max(1,plan.budget_minutes),done=Math.min(100,Math.max(0,plan.accounted_minutes/total*100)),planned=Math.min(100-done,Math.max(0,plan.scheduled_minutes/total*100));
 return <div className="db-ring-wrap"><svg viewBox="0 0 120 120" role="img" aria-label={plan.accounted_minutes+" completed estimated minutes, "+plan.scheduled_minutes+" scheduled minutes"}><circle cx="60" cy="60" r="49" fill="none" stroke="#e8e9e2" strokeWidth="10"/><g transform="rotate(-90 60 60)"><circle cx="60" cy="60" r="49" pathLength="100" fill="none" stroke="#146b43" strokeWidth="10" strokeDasharray={done+" "+(100-done)}/><circle cx="60" cy="60" r="49" pathLength="100" fill="none" stroke="#9bc9a8" strokeWidth="10" strokeDasharray={planned+" "+(100-planned)} strokeDashoffset={-done}/></g></svg><div><strong>{duration(plan.budget_minutes)}</strong><small>today's time</small></div></div>
}
export default function DashboardOverview(){
 const nav=useNavigate(),user=useAuthStore(s=>s.user),[menu,setMenu]=useState(false),budgetLock=useRef(false),[data,setData]=useState<Snapshot>(blank),[refresh,setRefresh]=useState(0),[selected,setSelected]=useState(0),[weekRequested,setWeekRequested]=useState(false),[budget,setBudget]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const [topicLabels,setTopicLabels]=useState<TopicLabels>({});
 useEffect(()=>{let active=true;void loadTopicLabels().then(labels=>{if(active)setTopicLabels(labels)});return()=>{active=false}},[]);
 const reload=useCallback(()=>setRefresh(v=>v+1),[]);
 const [companionVisible,setCompanionVisible]=useState(false),[evidenceRequested,setEvidenceRequested]=useState(false);
 const companionRef=useRef<HTMLDivElement>(null);
 useEffect(()=>{const node=companionRef.current;if(!node)return;if(typeof IntersectionObserver==="undefined"){setCompanionVisible(true);return;}const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){setCompanionVisible(true);observer.disconnect()}},{rootMargin:"150px"});observer.observe(node);return()=>observer.disconnect()},[]);
 useEffect(()=>{const controller=new AbortController();let active=true;setData(blank);
   async function load(key:Exclude<keyof Data,"week">){
   try{
    const v=await request(endpoints[key],{signal:controller.signal,cache:"no-store",timeoutMs:key==="today"?70_000:20_000},0);
    const value=validate(key,v);
    if(active){setData(old=>({...old,[key]:{status:"ready",data:value}}));if(key==="today")setBudget(String(value.budget_minutes))}
   }catch(e){if(active)setData(old=>({...old,[key]:{status:"error",error:e instanceof Error?e.message:"Unavailable"}}))}
  }
  // Give the canonical daily plan the first connection and avoid a cold-start fan-out.
   void load("today");
   void load("state");
  return()=>{active=false;controller.abort()}
 },[refresh,user?.id]);
 useEffect(()=>{
   if(!companionVisible&&!evidenceRequested)return;
  const c=new AbortController();let active=true;
  const keys:("preferences"|"activity")[]=companionVisible?["preferences","activity"]:["preferences"];
  for(const key of keys)void request(endpoints[key],{signal:c.signal,cache:"no-store",timeoutMs:20_000},0).then(v=>{const value=validate(key,v);if(active)setData(old=>({...old,[key]:{status:"ready",data:value}}))}).catch(e=>{if(active)setData(old=>({...old,[key]:{status:"error",error:e instanceof Error?e.message:"Unavailable"}}))});
  return()=>{active=false;c.abort()};
  },[companionVisible,evidenceRequested,refresh,user?.id]);
 useEffect(()=>{
   if(!evidenceRequested)return;
  const c=new AbortController();let active=true;
  void request(endpoints.evidence,{signal:c.signal,cache:"no-store",timeoutMs:20_000},0).then(v=>{const value=validate("evidence",v);if(active)setData(old=>({...old,evidence:{status:"ready",data:value}}))}).catch(e=>{if(active)setData(old=>({...old,evidence:{status:"error",error:e instanceof Error?e.message:"Unavailable"}}))});
  return()=>{active=false;c.abort()};
  },[evidenceRequested,refresh,user?.id]);
 useEffect(()=>{
   if(!weekRequested)return;
  const controller=new AbortController();let active=true;
  setData(old=>({...old,week:{status:"loading"}}));
  request(endpoints.week,{signal:controller.signal,cache:"no-store",timeoutMs:25_000},0)
   .then(v=>{const value=validate("week",v);if(active)setData(old=>({...old,week:{status:"ready",data:value}}))})
   .catch(e=>{if(active)setData(old=>({...old,week:{status:"error",error:e instanceof Error?e.message:"Unavailable"}}))});
  return()=>{active=false;controller.abort()}
  },[weekRequested,refresh,user?.id]);
 useEffect(()=>{const onShow=(e:PageTransitionEvent)=>{if(e.persisted)reload()};window.addEventListener("pageshow",onShow);return()=>window.removeEventListener("pageshow",onShow)},[reload]);
  const plan=data.today.data,pref=data.preferences.data,activity=data.activity.data,evidence=data.evidence.data,state=data.state.data,week=data.week.data?.days??[];
 const next=plan?.missions.find(m=>m.id===plan.next_action_id&&(m.status==="planned"||m.status==="in_progress"));
 const completed=plan?.missions.filter(m=>m.status==="completed")??[],valid=/^\d+$/.test(budget)&&Number(budget)<=720;
 async function saveBudget(e:FormEvent){e.preventDefault();if(!plan||!valid||budgetLock.current)return;budgetLock.current=true;setBusy(true);setError("");try{await request("/api/v1/study/today/budget",{method:"PUT",timeoutMs:25_000,body:JSON.stringify({date:plan.date,revision:plan.revision,minutes:Number(budget)})},0);reload()}catch(e){setError(e instanceof Error?e.message:"Budget not confirmed; refresh to reconcile.")}finally{budgetLock.current=false;setBusy(false)}}
 const shownWeek=week.map((d,i)=>i===0&&plan&&d.date===plan.date?plan:d);
 const day=shownWeek[selected]??shownWeek[0],weekMax=Math.max(1,...shownWeek.map(d=>d.budget_minutes));
 const measured=evidence?.skills.filter(s=>s.distinct_questions>0&&s.status!=="insufficient_evidence"&&((typeof s.mastery_level==="number"&&Number.isInteger(s.mastery_level)&&s.mastery_level>=0&&s.mastery_level<=5)||(typeof s.mastery_level==="string"&&/^level_[0-5]$/.test(s.mastery_level))))??[];
 const levelCounts=Array.from({length:6},(_,i)=>measured.filter(s=>s.mastery_level===i||s.mastery_level==="level_"+i).length);
  // The student-state projection is the authoritative resume contract. Keep it
  // usable while the optional daily-plan projection is still loading or
  // unavailable, so a cold /study/today response cannot strand the learner.
  const resumePath=state?.resume?.lesson_id?"/lessons/"+encodeURIComponent(state.resume.lesson_id):null;
  const nextDestination=next?missionDestination(next):null;
  const focusDestination=nextDestination??resumePath;
  const focusActionLabel=next
    ? next.status==="in_progress"?"Resume learning":"Start next activity"
    : resumePath?"Resume lesson":plan&&plan.budget_minutes>0?"Explore learning journey":"Open today's plan";
  const retentionChecks=state?.evidence.independent.retention_checks;
  const readinessScore=typeof state?.readiness.score==="number"?Math.round(state.readiness.score):null;
  const nextRevision=state?.revisions.next_due_at?new Date(state.revisions.next_due_at).toLocaleDateString("en-IN",{day:"numeric",month:"short"}):null;
 const firstName=user?.name?.trim().split(/\s+/)[0]||"there";
 const dateLabel=plan?.date?new Date(plan.date+"T12:00:00+05:30").toLocaleDateString("en-IN",{weekday:"long",day:"numeric",month:"long",timeZone:"Asia/Kolkata"}):"Your personal preparation space";
 return <div className="db-shell"><DeskNav open={menu} onClose={()=>setMenu(false)}/>{menu&&<button aria-label="Close navigation" className="db-backdrop" onClick={()=>setMenu(false)}/>}
 <main className="db-content" id="dashboard-content"><header className="db-topbar"><div className="db-breadcrumb"><button className="db-menu-toggle" onClick={()=>setMenu(true)} aria-label="Open navigation" aria-expanded={menu}><Menu size={22}/></button><span>Workspace</span><span className="db-slash">/</span><strong>Today</strong></div><div className="db-actions"><button className="db-icon-button" onClick={reload} aria-label="Refresh dashboard" title="Refresh dashboard"><RefreshCw size={17}/></button><Link className="db-top-settings" to="/prepare?area=profile"><Settings2 size={16}/> Preferences</Link></div></header>
 <div className="db-inner">
 <section className="db-welcome"><div><p className="db-kicker">{dateLabel}</p><h1>Welcome, {firstName}<span>.</span></h1><p>Your next activity and the work that matters today.</p></div><span className="db-live"><i className={data.today.status==="ready"?"db-live-on":data.today.status==="error"?"db-live-error":""}/>{data.today.status==="ready"?"Plan loaded":data.today.status==="error"?"Plan unavailable":"Loading plan"}</span></section>
 <div className="db-top-grid db-priority-grid"><section className="db-focus" aria-labelledby="db-focus-heading"><div className="db-focus-copy"><div className="db-overline"><span className="db-focus-badge"><Play size={13} fill="currentColor"/> YOUR NEXT MOVE</span><span>{next?next.kind.replaceAll("_"," "):"Daily preparation"}</span></div>
 <h2 id="db-focus-heading">{next?displayTopic(next.skill_id,next.title,topicLabels):resumePath?"Continue where you left off.":plan?.status==="rest_day"?"Take a well-earned rest.":plan?.status==="completed_available"?"Today's work is complete.":plan?"Build your foundations.":"Your next session."}</h2>
 <div className="db-focus-description">{next?<details><summary className="cursor-pointer">Why this topic?</summary><div className="mt-2 flex items-center gap-3"><span className="w-12 shrink-0"><GuideCreature state="idle"/></span><p><strong>Cresnel · </strong>{next.reason.join(" · ")||"Continue the next eligible activity in your personal plan."}</p></div></details>:resumePath?<p>Your saved lesson position is ready. The daily plan can continue loading in the background.</p>:plan?<p>{planEmptyMessage(plan)}</p>:<Status result={data.today}/>}</div>
 <div className="db-focus-actions">{focusDestination?<Link className="db-primary" to={focusDestination}>{focusActionLabel} <ArrowRight size={19}/></Link>:<Link className="db-primary" to={plan&&plan.budget_minutes>0?"/prepare?area=journey":"/prepare?area=today"}>{focusActionLabel} <ArrowRight size={19}/></Link>}{next&&<span><Clock size={16}/> {next.estimated_minutes} min</span>}</div></div></section>
 <details className="db-allocation-card"><summary className="db-routine-summary">Adjust today’s study time</summary><div className="db-section-head"><div><p className="db-kicker">TIME & FOCUS</p><h2>Study allocation</h2></div><Clock size={20}/></div>{plan?<><div className="db-ring-row"><AllocationRing plan={plan}/><div className="db-legend"><span><i className="db-done-dot"/>Completed estimate <b>{duration(plan.accounted_minutes)}</b></span><span><i className="db-plan-dot"/>Scheduled <b>{duration(plan.scheduled_minutes)}</b></span><span><i className="db-free-dot"/>Unallocated <b>{duration(plan.unallocated_minutes)}</b></span></div></div><form className="db-budget" onSubmit={saveBudget}><label htmlFor="desk-minutes">Today's minutes</label><div><input id="desk-minutes" inputMode="numeric" value={budget} onChange={e=>setBudget(e.target.value)}/><button className="db-secondary" disabled={!valid||busy}>{busy?"Saving…":"Replan"}</button></div></form>{error&&<p role="alert" className="db-error">{error}</p>}<p className="db-muted">Estimated time, not a timer.{plan.over_budget_minutes>0?" "+plan.over_budget_minutes+"m over budget.":""}</p></>:<Status result={data.today}/>}</details></div>
 <div className="db-main-grid db-learning-session"><section className="db-card db-timeline-card"><div className="db-section-head"><div><p className="db-kicker">YOUR STUDY SESSION</p><h2>Today's work</h2></div><Link to="/prepare?area=today" className="db-textlink">Full plan <ArrowUpRight size={16}/></Link></div><Status result={data.today}/>{plan&&<><div className="db-timeline-caption"><span>{completed.length} of {plan.missions.length} listed missions completed</span><strong>{duration(plan.scheduled_minutes)} scheduled</strong></div><div className="db-progress-track"><span style={{width:plan.missions.length?100*completed.length/plan.missions.length+"%":"0%"}}/></div>{plan.missions.length?<ol className="db-timeline">{plan.missions.map((m,i)=><li key={m.id} className={m.status==="completed"?"db-task-complete":m.id===plan.next_action_id?"db-task-next":""}><span className="db-step">{m.status==="completed"?<CheckCircle2 size={20}/>:String(i+1).padStart(2,"0")}</span><details className="db-task-body min-w-0 flex-1"><summary className="cursor-pointer"><strong>{displayTopic(m.skill_id,m.title,topicLabels)}</strong></summary><div className="mt-2 space-y-2"><small>{m.domain} · {m.kind}</small><p>{m.title}</p><span>{m.status.replaceAll("_"," ")}</span>{m.reason.length>0&&<p className="db-muted">{m.reason.join(" · ")}</p>}{(m.status==="planned"||m.status==="in_progress")&&missionDestination(m)&&<Link to={missionDestination(m)!} className="db-textlink">Open activity <ArrowRight size={15}/></Link>}</div></details><span className="db-task-minutes">{m.estimated_minutes}m</span></li>)}</ol>:<div className="db-empty-state"><BookOpen size={30} strokeWidth={1.4}/><p>{planEmptyMessage(plan)}</p><Link to="/prepare?area=companies" className="db-textlink">Explore question library <ArrowRight size={15}/></Link></div>}</>}</section>
</div>

  <section className="db-card db-intelligence-card" aria-labelledby="db-intelligence-heading"><div className="db-section-head"><div><p className="db-kicker">CANONICAL LEARNER STATE</p><h2 id="db-intelligence-heading">Evidence that guides your next move</h2></div><span className="db-muted">Server-owned signals</span></div><Status result={data.state}/>{state&&<div className="db-signal-grid">
    <article className="db-signal"><span className="db-signal-label">Resume</span>{state.resume&&resumePath?<><strong>Lesson in progress</strong><small>Step {state.resume.current_step_index+1} · {state.resume.lesson_id}</small><Link className="db-textlink" to={resumePath}>Resume lesson <ArrowRight size={15}/></Link></>:<><strong>Nothing paused</strong><small>No unfinished lesson session is recorded.</small></>}</article>
    <article className="db-signal"><span className="db-signal-label">Weekly progress</span><strong>{state.pace.attempts} recorded attempts</strong><small>Last {state.pace.window_days} days · trend {state.pace.trend}</small><small>{state.pace.minutes===null?"Time not recorded":"Server-recorded time: "+state.pace.minutes+" min"}</small></article>
    <article className="db-signal"><span className="db-signal-label">Retention</span><strong>{retentionChecks===null?"Not measured":retentionChecks+" delayed checks"}</strong><small>Independent evidence only; assisted practice is excluded.</small><Link className="db-textlink" to="/prepare?area=progress">View evidence <ArrowRight size={15}/></Link></article>
    <article className="db-signal"><span className="db-signal-label">Misconceptions</span><strong>{state.misconceptions.length?state.misconceptions.length+" recorded":"None recorded"}</strong>{state.misconceptions.length?<small>{state.misconceptions.slice(0,2).map(item=>item.name||item.misconception_id).join(" · ")}</small>:<small>No misconception observation is stored in the current state.</small>}<Link className="db-textlink" to="/prepare?area=today">Open today's repair plan <ArrowRight size={15}/></Link></article>
    <article className="db-signal"><span className="db-signal-label">Revision</span><strong>{state.revisions.due_count} due for review</strong><small>{nextRevision?"Next due "+nextRevision:"No next review date is recorded."}</small><Link className="db-textlink" to="/mistake-notebook">Review mistakes <ArrowRight size={15}/></Link></article>
    <article className="db-signal"><span className="db-signal-label">Readiness</span><strong>{readinessScore===null?"Not enough evidence":readinessScore+" / 100"}</strong><small>{state.readiness.status.replaceAll("_"," ")} · {Math.round(state.readiness.evidence_coverage*100)}% coverage</small><Link className="db-textlink" to="/skills">View skill evidence <ArrowRight size={15}/></Link></article>
  </div>}</section>

  <div ref={companionRef} className="db-main-grid db-daily-companion" style={{minHeight:160}}>{companionVisible&&<Suspense fallback={<p role="status">Loading preparation horizon…</p>}><StudyHorizonCard/></Suspense>}<div><Status result={data.activity}/>{activity&&<ConsistencyPanel data={activity} weekly={pref?.weekday_minutes}/>}</div></div>
 <details className="db-card db-secondary-details" onToggle={e=>{if(e.currentTarget.open)setWeekRequested(true)}}><summary className="db-routine-summary">Your next seven days</summary> <section className="db-card db-week-card"><div className="db-section-head"><div><p className="db-kicker">THE WEEK AHEAD</p><h2>Your study rhythm</h2></div><span className="db-muted">Conditional forecasts · not completed work</span></div><Status result={data.week}/>{shownWeek.length>0&&<><div className="db-week">{shownWeek.map((d,i)=><button key={d.date} aria-pressed={selected===i} onClick={()=>setSelected(i)} aria-label={d.date+", "+d.budget_minutes+" minutes available, "+d.scheduled_minutes+" scheduled"}><div className="db-week-bar"><span style={{height:100*d.budget_minutes/weekMax+"%"}}><i style={{height:Math.min(100,100*d.scheduled_minutes/Math.max(1,d.budget_minutes))+"%"}}/></span></div><strong>{duration(d.budget_minutes)}</strong><small>{i===0?"Today":new Date(d.date+"T12:00:00+05:30").toLocaleDateString("en-IN",{weekday:"short",timeZone:"Asia/Kolkata"})}</small></button>)}</div>{day&&<div className="db-week-detail"><div><strong>{day.date}</strong><span>{day.missions.length?day.missions.map(m=>m.title).join(" · "):planEmptyMessage(day)}</span></div><b>{day.scheduled_minutes}m scheduled</b></div>}</>}</section>
</details>
 <details className="db-card db-secondary-details" onToggle={e=>{if(e.currentTarget.open)setEvidenceRequested(true)}}><summary className="db-routine-summary">Targets and learning evidence</summary>{evidenceRequested&&data.today.status==="ready"&&<Suspense fallback={null}><RewardHud/></Suspense>} <section className="db-card db-target-card"><div className="db-section-head"><div><p className="db-kicker">YOUR DIRECTION</p><h2>Placement targets</h2></div><Target size={23} strokeWidth={1.6}/></div><Status result={data.preferences}/>{pref&&<><div className="db-profile-line"><span>Language <b>{pref.language==="cpp"?"C++":pref.language.toUpperCase()}</b></span><span>Weekly capacity <b>{duration(pref.weekday_minutes.reduce((a,b)=>a+b,0))}</b></span></div>{pref.targets.length?<div className="db-target-list">{pref.targets.map(t=>{const company=pref.options.find(o=>o.id===t.company_id);return <div className="db-target" key={t.company_id+":"+t.role_id}><span className="db-company-mark"><Building2 size={19}/></span><div><strong>{company?.name??t.company_id}</strong><small>{company?.roles.find(r=>r.id===t.role_id)?.name??t.role_id}{t.deadline?" · "+t.deadline:""}</small></div><ArrowUpRight size={15}/></div>})}</div>:<div className="db-empty-state db-target-empty"><Target size={30} strokeWidth={1.4}/><p>Choose the companies and roles you want to prepare for. Your plan can then prioritize relevant skills.</p></div>}</>}<Link to="/prepare?area=profile" className="db-secondary db-target-action">{pref?.targets.length?"Edit targets":"Choose targets"} <ArrowRight size={16}/></Link></section> <div className="db-insights"><section className="db-card"><div className="db-section-head"><div><p className="db-kicker">UNDERSTANDING</p><h2>Skill evidence</h2></div><BarChart3 size={21}/></div><Status result={data.evidence}/>{evidence&&<><p className="db-muted">{measured.length} of {evidence.skills.length} skills have a recorded mastery level and independent evidence.</p><div className="db-levels">{levelCounts.map((n,i)=><div key={i}><span>L{i}</span><div><i style={{width:100*n/Math.max(1,...levelCounts)+"%"}}/></div><b>{n}</b></div>)}</div><p className="db-muted">Unmeasured skills are not counted as level zero.</p></>}<Link className="db-textlink" to="/prepare?area=progress">View learning evidence <ArrowRight size={16}/></Link></section></div></details>
 <footer className="db-footer"><span>BountyCode · Placement studio</span><span>Plans adapt to available content and recorded evidence.</span></footer>
 </div></main><nav className="db-mobile-bottom" style={{gridTemplateColumns:`repeat(${navigation.length},minmax(0,1fr))`}} aria-label="Mobile workspace">{navigation.map(({label,to,icon:Icon},i)=><Link to={to} key={to} aria-current={i===0?"page":undefined}><Icon size={20}/><span>{label}</span></Link>)}</nav></div>
}
