import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowUpRight, BookOpen, Eye, RefreshCw, ShieldCheck, Users, UserPlus, Layers, Clock, ClipboardCheck } from "lucide-react";
import { founderMissionControlApi, type FounderMissionControlSnapshot, type FounderOverview } from "../services/api/founderMissionControl";
import { questionAnalyticsApi, type QuestionAnalyticsResponse } from "../services/api/questionAnalytics";
import useAuthStore from "../store/authStore";
import "./AdminDashboard.css";

type Count = {label:string;count:number};
type Slice = {label:string;views:number};
type Day = {date:string;views:number;active:number;signups:number};
type Overview = {
  as_of:string;days:number;timezone:string;coverage:string;
  metrics:{registered_users:number;today_signups:number;period_signups:number;verified_accounts:number;
    page_views:number;today_views:number;active_registered:number;recent_registered:number;
    recent_views:number;anonymous_views:number;learning_attempts:number;active_learners:number;first_view:string|null};
  daily:Day[];pages:Slice[];countries:Slice[];devices:Slice[];sources:Slice[];
  hourly:{hour:number;views:number}[];plans:Count[];activities:Count[];
  launch_metrics?: FounderOverview["launch_metrics"];
};
const nf = new Intl.NumberFormat("en-IN");
const n = (value:number) => nf.format(value);
const fmtDate = (date:string) => new Date(date).toLocaleDateString("en-IN",{day:"numeric",month:"short",timeZone:"UTC"});
function countryName(code:string) {
  if(code.length!==2)return code;
  try{return new Intl.DisplayNames(["en"],{type:"region"}).of(code.toUpperCase()) || code;}catch{return code;}
}
function Breakdown({title,subtitle,items,format=(v:string)=>v}:{title:string;subtitle:string;items:Slice[];format?:(v:string)=>string}){
  const max=Math.max(1,...items.map(x=>x.views));
  return <section className="fc-panel"><h2>{title}</h2><p className="fc-muted">{subtitle}</p>
    {items.length===0?<p className="fc-empty">No recorded activity for this period.</p>:
    <div className="fc-breakdown">{items.map(x=><div key={x.label}><div className="fc-row"><span>{format(x.label)}</span><strong>{n(x.views)}</strong></div>
      <div className="fc-track"><span style={{width:(100*x.views/max)+"%"}}/></div></div>)}</div>}</section>;
}
function Trend({data}:{data:Day[]}){
  const [series,setSeries]=useState<"views"|"active"|"signups">("views");
  const max=Math.max(1,...data.map(x=>x[series]));
  const points=data.map((d,i)=>[12+i*576/Math.max(1,data.length-1),180-d[series]/max*154]);
  const line=points.map(([x,y],i)=>(i?"L":"M")+x+","+y).join(" ");
  return <section className="fc-panel fc-trend"><div className="fc-row fc-wrap"><div><h2>Platform activity</h2><p className="fc-muted">Daily events · UTC</p></div>
    <div className="fc-segments" aria-label="Chart metric">{(["views","active","signups"] as const).map(k=><button key={k} aria-pressed={series===k} onClick={()=>setSeries(k)}>{k==="active"?"Active accounts":k==="views"?"Page views":"Signups"}</button>)}</div></div>
    <svg viewBox="0 0 600 200" role="img" aria-label={"Daily "+series+" trend; highest "+n(max)} className="fc-graph">
      <defs><linearGradient id="fc-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#138054" stopOpacity=".22"/><stop offset="100%" stopColor="#138054" stopOpacity="0"/></linearGradient></defs>
      {[26,77,128,180].map(y=><line key={y} x1="12" x2="588" y1={y} y2={y} stroke="#e4ebe6" strokeDasharray="4 5"/>)}
      {points.length>0&&<><path d={line+" L"+points[points.length-1][0]+",180 L12,180 Z"} fill="url(#fc-fill)"/><path d={line} fill="none" stroke="#138054" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round"/></>}
      {points.map(([x,y],i)=><circle key={data[i].date} cx={x} cy={y} r="3" fill="#138054"><title>{data[i].date+": "+n(data[i][series])}</title></circle>)}
    </svg>
    <div className="fc-row fc-muted"><span>{data[0]?fmtDate(data[0].date):"—"}</span><span>{data.length?fmtDate(data[data.length-1].date):"—"}</span></div>
    <details className="fc-details"><summary>View daily data</summary><div className="fc-table"><table><thead><tr><th>Date</th><th>Page views</th><th>Active accounts</th><th>Signups</th></tr></thead><tbody>{data.map(d=><tr key={d.date}><td>{fmtDate(d.date)}</td><td>{n(d.views)}</td><td>{n(d.active)}</td><td>{n(d.signups)}</td></tr>)}</tbody></table></div></details>
  </section>;
}
type DirectoryUser = {id:string;name:string;email:string;email_verified:boolean;plan:string;login_method:string;created_at:string|null;last_active:string|null};
type Directory = {total:number;page:number;limit:number;users:DirectoryUser[]};
function UserDirectory(){
  const [page,setPage]=useState(1),[data,setData]=useState<Directory|null>(null),[error,setError]=useState("");
  useEffect(()=>{
    const controller=new AbortController();
    setData(null);setError("");
    founderMissionControlApi.getDirectory(page, controller.signal)
      .then(d=>{if(!controller.signal.aborted)setData(d);})
      .catch(e=>{if(!controller.signal.aborted)setError(e.message||"Unable to load accounts");});
    return()=>controller.abort();
  },[page]);
  const date=(v:string|null)=>v?new Date(v).toLocaleString("en-IN"):"Unknown";
  return <section className="fc-panel"><div className="fc-row"><div><h2>Student directory</h2><p className="fc-muted">Private owner-only account records · never contains credentials</p></div><ShieldCheck size={20}/></div>
    {error&&<p className="fc-error" role="alert">{error}</p>}
    {!data&&!error&&<p role="status" className="fc-empty">Loading accounts…</p>}
    {data&&<><div className="fc-table fc-directory"><table><thead><tr><th>Name / email</th><th>Login method</th><th>Verified</th><th>Plan</th><th>Registered</th><th>Last account activity</th></tr></thead><tbody>{data.users.map(u=><tr key={u.id}><td><strong>{u.name}</strong><br/>{u.email}</td><td>{u.login_method}</td><td>{u.email_verified?"Yes":"No"}</td><td>{u.plan}</td><td>{date(u.created_at)}</td><td>{date(u.last_active)}</td></tr>)}</tbody></table></div>
    <div className="fc-toolbar"><span>{data.total} accounts · Page {page} of {Math.max(1,Math.ceil(data.total/data.limit))}</span><div className="fc-segments"><button disabled={page===1} onClick={()=>setPage(p=>p-1)}>Previous</button><button disabled={page*data.limit>=data.total} onClick={()=>setPage(p=>p+1)}>Next</button></div></div></>}
  </section>;
}

function pct(value:number|undefined|null){return value===undefined||value===null?"Unavailable":`${(value*100).toFixed(1)}%`;}
function count(value:number|undefined|null){return value===undefined||value===null?"Unavailable":n(value);}
function MissionMetric({label,value,detail,unavailable=false}:{label:string;value:string;detail:string;unavailable?:boolean}){
  return <div className={`fc-mission-metric${unavailable?" is-unavailable":""}`}><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>;
}
function contentPublishedCount(snapshot:FounderMissionControlSnapshot){
  const rows=snapshot.overview?.launch_metrics?.content_approval?.by_trust_and_serving_status||[];
  if(!rows.length)return null;
  return rows.reduce((total,row)=>total+(String(row.trust_status||"").toUpperCase()==="TRUSTED"&&String(row.serving_status||"").toUpperCase()==="PUBLISHED"?Number(row.count||0):0),0);
}
function MissionControl({snapshot}:{snapshot:FounderMissionControlSnapshot}){
  const overview=snapshot.overview;
  const launch=overview?.launch_metrics;
  const health=snapshot.runtime;
  const runtimeMetrics=health?.metrics;
  const compiler=health?.circuit_breakers?.compiler;
  const cache=health?.cache;
  const revenue=snapshot.revenue?.breakdown;
  const paidAccounts=revenue?.reduce((total,row)=>total+Number(row.subscriptions||0),0);
  const published=contentPublishedCount(snapshot);
  const latency=launch?.latency;
  const sourceErrors=Object.entries(snapshot.errors);
  return <section className="fc-mission" aria-labelledby="mission-control-title">
    <div className="fc-mission-heading"><div><span className="fc-eyebrow">MISSION CONTROL</span><h2 id="mission-control-title">Capability and operations</h2><p className="fc-muted">Only server-recorded owner metrics are shown. Missing telemetry stays explicit.</p></div><span className="fc-source-badge">Snapshot {new Date(snapshot.fetchedAt).toLocaleTimeString("en-IN")}</span></div>
    <div className="fc-mission-grid">
      <section className="fc-mission-panel"><h3>Student signal</h3><div className="fc-mission-metrics">
        <MissionMetric label="Registered" value={count(overview?.metrics?.registered_users)} detail="all accounts" unavailable={!overview}/>
        <MissionMetric label="Active learners" value={count(overview?.metrics?.active_learners)} detail="server-recorded attempts" unavailable={!overview}/>
        <MissionMetric label="D7 retention" value={pct(launch?.retention?.d7_rate)} detail={launch?.retention?.definition||"cohort evidence"} unavailable={!launch?.retention}/>
        <MissionMetric label="Mastery pairs" value={count(launch?.independent_mastery?.mastery_pairs)} detail="independent + server graded" unavailable={!launch?.independent_mastery}/>
        <MissionMetric label="Repair resolved" value={pct(launch?.repair_effectiveness?.resolved_rate)} detail="resolved retests / retests" unavailable={!launch?.repair_effectiveness}/>
      </div></section>
      <section className="fc-mission-panel"><h3>Trust and monetization</h3><div className="fc-mission-metrics">
        <MissionMetric label="Trusted + published" value={published===null?"Unavailable":n(published)} detail="question metadata state; not quality proof" unavailable={published===null}/>
        <MissionMetric label="Paid-plan accounts" value={paidAccounts===undefined?"Unavailable":n(paidAccounts)} detail={revenue?"plan counts only; amount not exposed":"billing breakdown unavailable"} unavailable={paidAccounts===undefined}/>
        <MissionMetric label="Revenue amount" value="Unavailable" detail="no reconciled processor amount in this source" unavailable/>
        <MissionMetric label="Visual coverage" value="Unavailable" detail="no canonical persisted visual rollup" unavailable/>
        <MissionMetric label="Offline sync" value="Unavailable" detail="no canonical founder sync rollup" unavailable/>
      </div></section>
      <section className="fc-mission-panel"><h3>Runtime evidence</h3><div className="fc-mission-metrics">
        <MissionMetric label="Compiler circuit" value={compiler?.state||"Unavailable"} detail={compiler?"health state, not execution latency":"runtime health unavailable"} unavailable={!compiler}/>
        <MissionMetric label="Cache" value={cache?.status||"Unavailable"} detail={cache?.stats?"live process cache stats attached":"cache status unavailable"} unavailable={!cache}/>
        <MissionMetric label="Request latency" value={latency?.available&&latency.value!==null&&latency.value!==undefined?`${latency.value} ms`:"Unavailable"} detail={latency?.reason||"no persisted latency source"} unavailable={!latency?.available}/>
        <MissionMetric label="Telemetry scope" value={runtimeMetrics?.scope||"Unavailable"} detail={runtimeMetrics?.persistent===false?"process-local; not a historical series":"persistence not reported"} unavailable={!runtimeMetrics}/>
        <MissionMetric label="Runtime status" value={health?.status||"Unavailable"} detail={health?.timestamp?`health checked ${new Date(health.timestamp).toLocaleTimeString("en-IN")}`:"health endpoint unavailable"} unavailable={!health}/>
      </div></section>
    </div>
    {sourceErrors.length>0&&<p className="fc-mission-note" role="status">Some sources were unavailable: {sourceErrors.map(([key,message])=>`${key} (${message})`).join(" · ")}</p>}
  </section>;
}

type QuestionMetric = Record<string, unknown>;

function questionMetric(response: QuestionAnalyticsResponse | null, key: string): QuestionMetric {
  const value = response?.metrics?.[key];
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}

function metricNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function metricLabel(metric: QuestionMetric, value: string) {
  if (value !== "Unavailable") return value;
  return typeof metric.reason === "string" && metric.reason ? metric.reason : "No sufficient persisted observations.";
}

function FounderMetric({label,value,detail,metric}:{label:string;value:string;detail:string;metric:QuestionMetric}){
  const unavailable=value==="Unavailable";
  return <div className={`fc-mission-metric${unavailable?" is-unavailable":""}`}><span>{label}</span><strong>{value}</strong><small>{unavailable?metricLabel(metric, value):detail}</small></div>;
}

function QuestionAnalyticsPanel({data,error,loading}:{data:QuestionAnalyticsResponse|null;error:string;loading:boolean}){
  const attempts=questionMetric(data,"attempts");
  const accuracy=questionMetric(data,"accuracy");
  const repairs=questionMetric(data,"repair_effectiveness");
  const retention=questionMetric(data,"retention");
  const offline=questionMetric(data,"offline_sync");
  const percentage=(metric:QuestionMetric)=>{const value=metricNumber(metric.rate);return value===null?"Unavailable":`${(value*100).toFixed(1)}%`;};
  const countValue=(metric:QuestionMetric,key:string)=>{const value=metricNumber(metric[key]);return value===null?"Unavailable":n(value);};
  const privacy=data?.privacy||{};
  const suppressed=privacy.cohort_suppressed===true;
  const distinctStudents=metricNumber(privacy.distinct_students_observed);
  const minimumStudents=metricNumber(privacy.minimum_distinct_students);
  return <section className="fc-panel" aria-labelledby="question-analytics-title">
    <div className="fc-row fc-wrap"><div><h2 id="question-analytics-title">Question intelligence</h2><p className="fc-muted">Privacy-safe aggregate metrics from server-persisted question evidence.</p></div><span className="fc-source-badge">{data?.window?.days||30} days</span></div>
    {loading&&<p role="status" className="fc-empty">Loading question evidence…</p>}
    {!loading&&error&&<div role="alert" className="fc-error"><strong>Question analytics unavailable.</strong> {error}</div>}
    {!loading&&!error&&data&&<>
      {suppressed&&<p role="status" className="fc-mission-note">Aggregate metrics are unavailable until at least {minimumStudents||5} distinct students are observed. Current cohort: {distinctStudents??0}. No user-level data is shown.</p>}
      <div className="fc-mission-metrics">
        <FounderMetric label="Attempts" value={countValue(attempts,"count")} detail="persisted learning attempts" metric={attempts}/>
        <FounderMetric label="Accuracy" value={percentage(accuracy)} detail="server-graded pass rate" metric={accuracy}/>
        <FounderMetric label="Repair improved" value={percentage(repairs)} detail="linked before/after pairs" metric={repairs}/>
        <FounderMetric label="Retention" value={percentage(retention)} detail="passed on a later UTC date" metric={retention}/>
        <FounderMetric label="Offline sync" value={countValue(offline,"observed_events")} detail="consented persisted sync observations" metric={offline}/>
      </div>
      <p className="fc-muted">No question statements, answers, code, or student identifiers are returned by this projection. Missing observations remain unavailable.</p>
    </>}
  </section>;
}
export default function AdminDashboard(){
  const {user,loading}=useAuthStore();
  const allowed=!loading&&user?.is_admin===true&&user?.role==="admin";
  const [days,setDays]=useState(30);
  const [revision,setRevision]=useState(0);
  const [data,setData]=useState<Overview|null>(null);
  const [mission,setMission]=useState<FounderMissionControlSnapshot|null>(null);
  const [busy,setBusy]=useState(true);
  const [error,setError]=useState("");
  const [questionAnalytics,setQuestionAnalytics]=useState<QuestionAnalyticsResponse|null>(null);
  const [questionAnalyticsBusy,setQuestionAnalyticsBusy]=useState(true);
  const [questionAnalyticsError,setQuestionAnalyticsError]=useState("");
  useEffect(()=>{
    if(!allowed){setData(null);return;}
    const controller=new AbortController();
    setBusy(true);setError("");setData(null);setMission(null);
    founderMissionControlApi.getSnapshot(days, controller.signal)
      .then(result=>{if(!controller.signal.aborted){setMission(result);setData(result.overview as Overview|null);}})
      .catch(e=>{if(!controller.signal.aborted)setError(e?.message||"Analytics unavailable");})
      .finally(()=>{if(!controller.signal.aborted)setBusy(false);});
    return()=>controller.abort();
  },[allowed,user?.id,days,revision]);
  useEffect(()=>{
    if(!allowed){setQuestionAnalytics(null);setQuestionAnalyticsBusy(false);return;}
    const consent: "granted" | "denied" = typeof window!=="undefined"&&window.localStorage.getItem("cookie_consent")==="accepted"?"granted":"denied";
    if(consent!=="granted"){
      setQuestionAnalytics(null);setQuestionAnalyticsError("Explicit analytics consent is required for founder question metrics.");setQuestionAnalyticsBusy(false);return;
    }
    const controller=new AbortController();
    setQuestionAnalyticsBusy(true);setQuestionAnalyticsError("");setQuestionAnalytics(null);
    questionAnalyticsApi.getFounder(days,"granted")
      .then(result=>{if(!controller.signal.aborted)setQuestionAnalytics(result);})
      .catch(e=>{if(!controller.signal.aborted)setQuestionAnalyticsError(e?.message||"Founder question analytics are unavailable.");})
      .finally(()=>{if(!controller.signal.aborted)setQuestionAnalyticsBusy(false);});
    return()=>controller.abort();
  },[allowed,user?.id,days,revision]);
  if(loading)return <p className="fc-empty">Checking admin access…</p>;
  if(!allowed)return <main className="fc-shell"><header className="fc-header"><div><span className="fc-eyebrow"><ShieldCheck size={16}/> RESTRICTED ACCESS</span><h1>Owner access required.</h1><p>Your authenticated account does not have server-granted administrator privileges.</p></div><Link to="/dashboard">Return to student dashboard</Link></header></main>;
  const m=data?.metrics;
  const stats=[
    {label:"Registered accounts",value:m?.registered_users,sub:"All time · includes test/admin accounts",Icon:Users},
    {label:"New registrations today",value:m?.today_signups,sub:"Since midnight UTC",Icon:UserPlus},
    {label:"Recorded page views",value:m?.page_views,sub:"Selected period · not unique visitors",Icon:Eye},
    {label:"Active registered users",value:m?.active_registered,sub:"Accounts with tracked page views",Icon:Activity},
    {label:"Learning attempts",value:m?.learning_attempts,sub:"Durable student activity",Icon:BookOpen},
    {label:"Active learners",value:m?.active_learners,sub:"Distinct accounts with attempts",Icon:Layers},
  ];
  return <main className="fc-shell">
    <header className="fc-header"><div><span className="fc-eyebrow"><ShieldCheck size={16}/> BOUNTYCODE / FOUNDER CONSOLE</span><h1>Platform intelligence<span>.</span></h1><p>Understand adoption, traffic and learning activity from one place.</p></div><div className="fc-actions"><Link to="/admin/question-review"><ClipboardCheck size={16}/> Question review</Link><Link to="/security/mfa"><ShieldCheck size={16}/> Account security</Link><Link to="/dashboard">Student dashboard <ArrowUpRight size={16}/></Link><button onClick={()=>setRevision(v=>v+1)} disabled={busy}><RefreshCw size={16} className={busy?"fc-spin":""}/> Refresh</button></div></header>
    <div className="fc-toolbar"><span><span className="fc-dot"/> {data?"PostgreSQL snapshot":busy?"Loading analytics":"Analytics unavailable"}</span><div className="fc-segments">{[7,30,90].map(d=><button key={d} onClick={()=>setDays(d)} aria-pressed={days===d}>{d} days</button>)}</div></div>
    {error&&<div role="alert" className="fc-error"><strong>Unable to load analytics.</strong> {error} <button onClick={()=>setRevision(v=>v+1)}>Retry</button></div>}
    <div className="fc-grid fc-kpis">{stats.map(({label,value,sub,Icon})=><section key={label} className="fc-panel fc-kpi"><div className="fc-row"><span>{label}</span><Icon size={19}/></div><strong>{value===undefined?"—":n(value)}</strong><p>{sub}</p></section>)}</div>
    {data&&<><div className="fc-grid fc-wide"><Trend data={data.daily}/><section className="fc-panel fc-pulse"><div className="fc-row"><h2>Activity pulse</h2><Activity size={20}/></div><p className="fc-muted">Last five minutes of recorded page views</p><strong>{n(data.metrics.recent_views)}</strong><p>Page views</p><hr/><strong>{n(data.metrics.recent_registered)}</strong><p>Distinct signed-in accounts</p><hr/><div className="fc-row"><span>Anonymous page views</span><b>{n(data.metrics.anonymous_views)}</b></div><div className="fc-row"><span>Signups this period</span><b>{n(data.metrics.period_signups)}</b></div><div className="fc-row"><span>Verified accounts</span><b>{n(data.metrics.verified_accounts)}</b></div></section></div>
    <div className="fc-grid fc-pair"><Breakdown title="Most visited pages" subtitle="Route and preparation area" items={data.pages}/><Breakdown title="Visitor countries" subtitle="Approximate edge location · unknown if unavailable" items={data.countries} format={countryName}/><Breakdown title="Devices" subtitle="Browser-reported device categories" items={data.devices}/><Breakdown title="Traffic sources" subtitle="Referrer categories, not personal URLs" items={data.sources}/><Breakdown title="Account plans" subtitle="Current account plan, not verified payment revenue" items={data.plans.map(x=>({label:x.label,views:x.count}))}/><Breakdown title="Learning activity" subtitle="Attempt types in the selected period" items={data.activities.map(x=>({label:x.label,views:x.count}))}/></div>
    <section className="fc-panel"><h2>Hourly traffic</h2><p className="fc-muted">Time of day in UTC, summed over selected period</p><div className="fc-hours">{Array.from({length:24},(_,h)=>{const views=data.hourly.find(x=>x.hour===h)?.views||0;const max=Math.max(1,...data.hourly.map(x=>x.views));return <div key={h} title={h+":00 UTC · "+n(views)+" views"}><div className="fc-hour-track"><span style={{height:100*views/max+"%"}}/></div><small>{h%3===0?String(h).padStart(2,"0"):""}</small></div>;})}</div></section>
    <footer className="fc-note"><Clock size={16}/><div>Snapshot: {new Date(data.as_of).toLocaleString("en-IN")} · {data.coverage} Historical activity before tracking was connected may be absent. Revenue is not shown until verified payment records are available.</div></footer></>}
    {mission&&<MissionControl snapshot={mission}/>}
    <QuestionAnalyticsPanel data={questionAnalytics} error={questionAnalyticsError} loading={questionAnalyticsBusy}/>
    {data&&<UserDirectory key={user?.id}/> }
    {busy&&<p role="status" className="fc-empty">Loading real analytics from the database…</p>}
  </main>;
}
