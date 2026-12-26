import type {Control,Demo,Frame} from "./contracts";
type Values=Record<string,number>;
type State=[string,string|number];
type Stage=[string,string,State[]];
const c=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const frame=([title,narration,state]:Stage,output?:string):Frame=>({title,narration,cells:state.map(([label,value])=>({label,value:String(value)})),...(output===undefined?{}:{output})});
function lab(id:string,title:string,rule:string,trap:string,controls:Control[],simulate:(v:Values)=>[Stage[],string|number]):Demo{
 return {id:"dbms-"+id,title,purpose:rule,trap,shortcut:rule,controls,trace:v=>{const [stages,result]=simulate(v);return [...stages.map(s=>frame(s)),frame(["Result",rule,[["Answer",result]]],String(result))]}};
}
export type FD={left:string;right:string};
export function closure(seed:string,fds:FD[]):string{
 const found=new Set(seed);let changed=true;while(changed){changed=false;for(const fd of fds){if([...fd.left].every(a=>found.has(a)))for(const a of fd.right)if(!found.has(a)){found.add(a);changed=true}}}return [...found].sort().join("");
}
const includes=(all:string,part:string)=>[...part].every(a=>all.includes(a));
const dependencyClosure=lab("closure","Derive an attribute closure","Apply dependencies whose entire determinant is already present until no new attributes appear.","A determinant must be contained in the closure, not merely intersect it.",[c("seed","Initial attributes (0=A, 1=B, 2=AB)",0,2,0),c("bridge","Include B→C (1=yes)",0,1,1),c("extra","Include AC→D (1=yes)",0,1,1)],({seed,bridge,extra})=>{const initial=["A","B","AB"][seed],fds:FD[]=[{left:"A",right:"B"},...(bridge?[{left:"B",right:"C"}]:[]),...(extra?[{left:"AC",right:"D"}]:[])],s:Stage[]=[["Start","Use only the given dependencies.",[["Seed",initial],["FDs",fds.map(x=>x.left+"→"+x.right).join(", ")]]]];let set=initial;for(let i=0;i<fds.length+1;i++){let next=set;for(const fd of fds){if(includes(next,fd.left)){const expanded=[...new Set(next+fd.right)].sort().join("");if(expanded!==next){s.push(["Apply "+fd.left+"→"+fd.right,"All determinant attributes are available.",[["Before",next],["After",expanded]]]);next=expanded}}}s.push(["Closure",next===set?"No more derivable attributes.":"Apply all reachable dependencies.",[["Before",set],["After",next]]]);if(next===set)break;set=next}return [s,set]});
type KeyKind="superkey"|"candidate"|"full"|"partial"|"trivial";
function keyLab(kind:KeyKind):Demo{
 const rule=kind==="superkey"?"A superkey determines all attributes, even if it contains redundant attributes.":kind==="candidate"?"A candidate key is a superkey with no proper subset that is also a superkey.":kind==="full"?"A dependency is full when no proper subset of its determinant determines the RHS.":kind==="partial"?"A non-prime attribute depending on part of a composite candidate key is a 2NF violation.":"A dependency is trivial if every RHS attribute is already on the left.";
 return lab("fd-"+kind,kind+" dependency/key test",rule,"Minimality is a logical property of the declared dependencies, not just of the current sample rows.",[c("mode","FD set (0=AB→C, 1=A→C, 2=A→BC)",0,2,0),...(kind==="partial"?[]:[c("selected","Left attributes (0=A, 1=B, 2=AB)",0,2,2)]),...(kind==="trivial"?[c("rhs","Right attributes (0=A, 1=B, 2=C)",0,2,0)]:[])],({mode,selected=2,rhs=2})=>{
 const fds:FD[]=[{left:mode===0?"AB":"A",right:mode===2?"BC":"C"}],left=["A","B","AB"][selected],target=kind==="trivial"?["A","B","C"][rhs]:"C",full=closure(left,fds);
 const proper=["","A","B"].filter(s=>s!==left&&includes(left,s));
 const superkey=includes(full,"ABC"),determines=includes(full,target),subset=proper.find(s=>includes(closure(s,fds),kind==="candidate"?"ABC":target));
 const answer=kind==="superkey"?superkey:kind==="candidate"?superkey&&subset===undefined:kind==="full"?determines&&subset===undefined:kind==="partial"?mode===1:includes(left,target);
 const stages:Stage[]=[["Declared relationship","Test the dependency set over relation ABC.",[["FD",fds[0].left+"→"+fds[0].right],["Selected",left],["Target",kind==="candidate"||kind==="superkey"?"ABC":target]]],["Compute closure","Compare the determinant and any relevant proper subsets.",[["Closure",full],...proper.map(s=>[s||"empty",closure(s,fds)] as State)]]];
 if(kind==="partial")stages.push(["Identify candidate key","For AB→C and A→C, AB is minimal; for A→BC, A alone is a key.",[["Candidate key",mode===2?"A":"AB"],["Non-prime C",mode===1?"depends on A":"not partially dependent"]]]);
 return [stages,answer?"yes":"no"];
 });
}
type Inference="reflexive"|"augment"|"transitive"|"union"|"split"|"redundant"|"extraneous"|"lossless";
function inferenceLab(kind:Inference):Demo{
 const rules:Record<Inference,string>={reflexive:"If Y is a subset of X, X→Y follows.",augment:"From X→Y infer XZ→YZ.",transitive:"From X→Y and Y→Z infer X→Z.",union:"From X→Y and X→Z infer X→YZ.",split:"A multi-attribute RHS can be split into singleton dependencies.",redundant:"An FD is redundant when the rest of the set already implies it.",extraneous:"A determinant attribute is extraneous if removing it preserves the implication.",lossless:"Binary decomposition is lossless when the common attributes determine either component."};
 return lab("inference-"+kind,kind+" functional dependency rule",rules[kind],"Check implication from the declared dependencies, not one accidental sample.",[c("enabled","Include supporting dependency (1=yes)",0,1,1)],({enabled})=>{
 let fds:FD[]=[],seed="",target="",answer:string|number="",stages:Stage[]=[];
 switch(kind){
 case "reflexive":seed="AB";target=enabled?"A":"C";break;
 case "augment":fds=enabled?[{left:"A",right:"B"}]:[];seed="AC";target="BC";break;
 case "transitive":fds=[{left:"A",right:"B"},...(enabled?[{left:"B",right:"C"}]:[])];seed="A";target="C";break;
 case "union":fds=[{left:"A",right:"B"},...(enabled?[{left:"A",right:"C"}]:[])];seed="A";target="BC";break;
 case "split":fds=[{left:"A",right:enabled?"BC":"B"}];seed="A";target="C";stages.push(["Split RHS","Create one FD per RHS attribute.",[["Original","A→"+fds[0].right],["Split",[...fds[0].right].map(x=>"A→"+x).join(", ")]]]);break;
 case "redundant":fds=[{left:"A",right:"B"},...(enabled?[{left:"B",right:"C"}]:[])];seed="A";target="C";break;
 case "extraneous":fds=[{left:"AB",right:"C"},...(enabled?[{left:"A",right:"B"}]:[])];seed="A";target="C";break;
 case "lossless":fds=enabled?[{left:"B",right:"A"}]:[];seed="B";target="A or C";break;
 }
 const found=closure(seed,fds);answer=(kind==="lossless"?includes(found,"AB")||includes(found,"BC"):includes(found,target))?"yes":"no";
 return [[["Premises","Use only the dependencies shown.",[["FDs",fds.map(x=>x.left+"→"+x.right).join(", ")||"none"],["Seed",seed],["Target",target]]],...stages,["Compute closure","Compare the derived attributes to the target.",[["Closure",found],["Implied",answer]]]],answer];
 });
}
type Anomaly="insertion"|"update"|"deletion"|"decomposition"|"spurious";
function anomalyLab(kind:Anomaly):Demo{
 const rules:Record<Anomaly,string>={insertion:"A mixed enrollment relation cannot record a course independently of students.",update:"Duplicated course names must be updated consistently across enrollment rows.",deletion:"Deleting the last enrollment can erase the only stored course fact.",decomposition:"Store course facts separately and reference their key from enrollments.",spurious:"Joining lossy projections can invent combinations that never existed."};
 return lab("anomaly-"+kind,kind+" in relational design",rules[kind],"A current sample that happens to be consistent does not remove the structural risk.",[c("separate","Use corrected design (1=yes)",0,1,0)],({separate})=>{
 if(kind==="spurious"){const original=[["A","X","1"],["B","X","2"]],left=original.map(r=>[r[0],r[1]]),right=original.map(r=>[r[1],r[2]]),out=separate?original:left.flatMap(l=>right.filter(r=>l[1]===r[0]).map(r=>[l[0],l[1],r[1]]));return [[["Original","Two observed triples.",original.map((r,i)=>["Row "+i,r.join(",")] as State)],["Join projections",separate?"Keep complete identifying information.":"Joining only on B allows all matching combinations.",out.map((r,i)=>["Joined "+i,r.join(",")] as State)]],out.length-original.length]}
 const before:Stage=["Initial design","Both enrollments refer to course C1.",[["Enrollment 1","S1,C1"+(separate?"":",Algorithms")],["Enrollment 2","S2,C1"+(separate?"":",Algorithms")],...(separate?[["Course table","C1,Algorithms"] as State]:[])]];
 if(kind==="insertion")return [[before,["Insert new course","Try to create C2 with no enrollment.",[["C2 exists",separate?"yes":"cannot represent without an enrollment"]]]],separate?"stored":"blocked"];
 if(kind==="update")return [[before,["Rename course","Change Algorithms to Systems using one update.",[["S1 course","Systems"],["S2 course",separate?"Systems":"Algorithms"]]]],separate?"consistent":"inconsistent"];
 if(kind==="deletion")return [[before,["Remove all enrollments","Delete both student-course links.",[["Enrollments",0],["C1 course fact",separate?"retained":"lost"]]]],separate?"retained":"lost"];
 return [[before,["Represent course facts",separate?"One course row and two referencing enrollment rows.":"Course name repeated in both enrollment rows.",[["Stored course-name copies",separate?1:2]]]],separate?1:2];
 });
}
type Tx="nonrepeatable"|"phantom"|"lost"|"skew"|"read-committed"|"serializable"|"shared"|"exclusive";
function txLab(kind:Tx):Demo{
 const rules:Record<Tx,string>={nonrepeatable:"A later read can observe a different committed value under a statement-snapshot policy.",phantom:"A repeated predicate can observe a changed qualifying row set.",lost:"Writing a stale read-modify-write result may overwrite another update.",skew:"Disjoint writes can violate a shared invariant when both transactions act on stale snapshots.","read-committed":"Read committed excludes uncommitted values; a later statement can see new committed data.",serializable:"A successful serializable schedule must be equivalent to some serial order; conflicts can require retry.",shared:"Two shared locks are compatible under the modeled lock protocol.",exclusive:"An exclusive lock conflicts with shared and exclusive locks."};
 const controls=kind==="shared"||kind==="exclusive"?[c("requested","Second lock (0=S, 1=X)",0,1,0)]:[c("protected",kind==="read-committed"?"T2 commits before T1 second read (1=yes)":kind==="phantom"||kind==="nonrepeatable"?"Stable snapshot (1=yes)":"Use modeled conflict prevention (1=yes)",0,1,0)];
 return lab("tx-"+kind,kind.replace(/-/g," "),rules[kind],"This is a bounded schedule illustration, not a claim that every DBMS implements isolation identically.",controls,v=>{
 const p=!!v.protected;
 if(kind==="shared"||kind==="exclusive"){const holder=kind==="shared"?"S":"X",request=v.requested?"X":"S",ok=holder==="S"&&request==="S";return [[["Existing holder","T1 holds a lock.",[["T1",holder]]],["Request","T2 requests a lock on the same resource.",[["T1",holder],["T2",request],["Decision",ok?"grant":"wait"]]]],ok?"grant":"wait"]}
 if(kind==="nonrepeatable"||kind==="read-committed"){const second=kind==="read-committed"?(p?20:10):(p?10:20);return [[["First read","T1 sees committed value 10.",[["T1",10]]],["Concurrent write",kind==="read-committed"&&!p?"T2 has not committed.":"T2 commits value 20.",[["T2",20]]],["Second read",kind==="read-committed"?"Read only committed state at statement start.":p?"Stable snapshot retains original version.":"New statement sees the new commit.",[["T1",second]]]],second]}
 if(kind==="phantom")return [[["First query","Two rows meet score≥50.",[["Qualifying IDs","1,2"]]],["Concurrent insert","T2 commits another qualifying row.",[["Inserted ID",3]]],["Repeat query",p?"Same snapshot.":"New statement snapshot.",[["Qualifying IDs",p?"1,2":"1,2,3"]]]],p?2:3];
 if(kind==="lost")return [[["Read","Both transactions read counter 10.",[["T1",10],["T2",10]]],["T1 updates","T1 adds 2 and commits.",[["Counter",12]]],["T2 updates",p?"T2 re-reads current 12 before adding 3.":"T2 writes stale 10+3.",[["Counter",p?15:13]]]],p?15:13];
 return [[["Invariant","At least one doctor must remain on call.",[["A","on"],["B","on"]]],["Read snapshots","Both transactions observe another doctor on call.",[["T1","B on"],["T2","A on"]]],["Attempt writes",p?"Conflict prevention allows one change and rejects or rechecks the other.":"Both write different rows and commit.",[["A","off"],["B",p?"on":"off"]]]],p?"invariant holds":"invariant violated"];
 });
}
type Recovery="wal"|"redo"|"undo";
function recoveryLab(kind:Recovery):Demo{
 const rule=kind==="wal"?"Log information needed for recovery must be durable before the corresponding dirty page is flushed.":kind==="redo"?"Reapply a durable committed change that is missing from the data page.":"Reverse an uncommitted update in a recovery design that requires undo.";
 return lab("recovery-"+kind,kind.toUpperCase()+" recovery trace",rule,"Actual database recovery algorithms differ; this is a deliberately small physical-value model.",[c("old","Original data value",0,20,5),c("delta","Value increment",1,10,3),c("flushed",kind==="wal"?"Log is durable (1=yes)":"Updated page already flushed (1=yes)",0,1,0)],({old,delta,flushed})=>{
 const next=old+delta;
 if(kind==="wal")return [[["Write in memory","Update page and generate the needed log record.",[["Page",next],["Log durable",flushed?"yes":"no"]]],["Flush decision",flushed?"Required log is durable.":"Flush must wait for log durability.",[["Flush allowed",flushed?"yes":"no"]]]],flushed?"allowed":"wait"];
 return [[["Before crash",kind==="redo"?"Commit is durable.":"Transaction is uncommitted.",[["Old value",old],["Logged new value",next],["On disk",flushed?next:old]]],["Recovery",kind==="redo"?"Ensure the committed value exists.":"Remove any surviving uncommitted effect.",[["Recovered value",kind==="redo"?next:old]]]],kind==="redo"?next:old];
 });
}
const byNumber:Record<number,Demo>={
 22:keyLab("superkey"),23:keyLab("candidate"),38:anomalyLab("insertion"),39:anomalyLab("update"),40:anomalyLab("deletion"),41:anomalyLab("decomposition"),42:dependencyClosure,43:inferenceLab("reflexive"),44:inferenceLab("augment"),45:inferenceLab("transitive"),46:keyLab("trivial"),47:keyLab("full"),48:keyLab("partial"),50:inferenceLab("split"),51:inferenceLab("extraneous"),52:inferenceLab("redundant"),53:inferenceLab("union"),54:inferenceLab("lossless"),55:anomalyLab("spurious"),58:txLab("nonrepeatable"),59:txLab("phantom"),60:txLab("lost"),61:txLab("skew"),62:txLab("read-committed"),63:txLab("serializable"),64:txLab("shared"),65:txLab("exclusive"),66:recoveryLab("wal"),68:recoveryLab("redo"),69:recoveryLab("undo")
};
export const dbmsLabs=Object.values(byNumber);
export const dbmsBindings:Readonly<Record<string,string>>=Object.fromEntries(Object.entries(byNumber).map(([n,d])=>["kinetic.dbms.extension."+n.padStart(3,"0")+".v3",d.id]));
