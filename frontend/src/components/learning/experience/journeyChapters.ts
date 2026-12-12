export const chapters=[
 {id:'foundations',name:'The Harbor',subtitle:'Build your programming foundations',description:'Understand how programs think, store information and make decisions.',domains:['computational_thinking','ct','pseudocode','pseudo','shared_programming','absolute_beginner','architecture','coding','programming','foundations','c','cpp','c++','python','java']},
 {id:'algorithms',name:'The Wilds',subtitle:'Discover problem-solving patterns',description:'Learn to recognize patterns and turn them into algorithms.',domains:['dsa','algorithms','data_structures']},
 {id:'systems',name:'The Citadel',subtitle:'Understand how software works',description:'Connect databases, operating systems, networks and software engineering.',domains:['sql','dbms','database','os','cn','networking','computer_networks','oop','cs_fundamentals','git','git_se','software_engineering']},
 {id:'placement',name:'The Summit',subtitle:'Apply your skills to placements',description:'Build aptitude, reasoning and interview competence.',domains:['aptitude','quant','quantitative_aptitude','reasoning','logical_reasoning','verbal','verbal_ability','interview','hr','placement']},
 {id:'other',name:'Beyond the Map',subtitle:'Explore additional skills',description:'Additional released curriculum, outside the main chapters.',domains:[]}
] as const;
export function chapterFor(domain:string){const key=domain.toLowerCase().trim().replace(/[ .-]+/g,'_');return chapters.find(c=>(c.domains as readonly string[]).includes(key))??chapters[4]}
export function chapterGroups<T>(items:T[],domain:(item:T)=>string){return chapters.map(chapter=>({chapter,items:items.filter(item=>chapterFor(domain(item)).id===chapter.id)})).filter(group=>group.items.length>0)}
