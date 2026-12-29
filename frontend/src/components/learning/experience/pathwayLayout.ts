/** Presentation grouping only; canonical scope and evidence remain server-owned. */
export type Pathway={goal:'foundations'|'internships'|'placements';languages:string[];weekly_minutes:number;target_count:number};
const strands=[
 {id:'code',label:'Programming',caption:'Think, express, implement',color:'#246451',domains:['computational_thinking','pseudocode','coding','programming','c','cpp','python','java']},
 {id:'algorithms',label:'Algorithms',caption:'Solve efficiently',color:'#386a8c',domains:['dsa']},
 {id:'data',label:'Data & core CS',caption:'Connect systems',color:'#79694b',domains:['sql','dbms','cs_fundamentals','os','networking','architecture','internet']},
 {id:'numbers',label:'Quantitative aptitude',caption:'Compute and interpret',color:'#94623d',domains:['aptitude']},
 {id:'reasoning',label:'Logical reasoning',caption:'Recognize structure',color:'#6b638a',domains:['reasoning']},
 {id:'verbal',label:'Verbal & communication',caption:'Read and articulate',color:'#82586b',domains:['verbal','communication']},
 {id:'engineering',label:'Engineering practice',caption:'Build reliable projects',color:'#526c72',domains:['projects','software_engineering','sdlc','git','system_design']},
 {id:'interview',label:'Interview preparation',caption:'Explain and demonstrate',color:'#8b584e',domains:['technical_interview','interview','behavioral','behavioral_interview','resume']}
] as const;
const names:Record<string,string>={computational_thinking:'Computational thinking',pseudocode:'Pseudocode',coding:'Programming fundamentals',programming:'Programming',c:'C',cpp:'C++',python:'Python',java:'Java',dsa:'Data structures & algorithms',sql:'SQL',dbms:'DBMS',cs_fundamentals:'Core CS & OOP',os:'Operating systems',networking:'Computer networks',architecture:'Computer architecture',aptitude:'Quantitative aptitude',reasoning:'Logical reasoning',verbal:'Verbal ability',communication:'Communication',technical_interview:'Technical interview',behavioral_interview:'HR interview',behavioral:'Behavioral skills',resume:'Resume',interview:'Interview skills',sdlc:'SDLC',internet:'Internet fundamentals',software_engineering:'Software engineering',system_design:'System design'};
export const subjectName=(id:string)=>names[id]??id.replaceAll('_',' ');
export const skillName=(id:string)=>id.split('.').slice(1).join(' · ').replaceAll('_',' ');
export function pathwayLanes<T extends {domain:string}>(domains:T[]){
 const lookup=new Map(domains.map(d=>[d.domain,d]));
 const used=new Set<string>();
 const lanes=strands.flatMap(s=>{const nodes=s.domains.flatMap(id=>{const node=lookup.get(id);if(!node||used.has(id))return [];used.add(id);return [node]});return nodes.length?[{id:s.id,label:s.label,caption:s.caption,color:s.color,nodes}]:[]});
 const other=domains.filter(d=>!used.has(d.domain)).sort((a,b)=>a.domain.localeCompare(b.domain));
 return other.length?[...lanes,{id:'other',label:'Further skills',caption:'Extend your knowledge',color:'#647266',nodes:other}]:lanes;
}
