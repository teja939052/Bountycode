export default function IslandArt({domain,mastered,recommended}:{domain:string;mastered:boolean;recommended:boolean}){
 const id=domain.toLowerCase().replaceAll(' ','_');
 const coding=['coding','programming','c','cpp','python','java','computational_thinking','pseudocode'].includes(id);
 const data=['sql','dbms','database'].includes(id);
 const logic=['aptitude','reasoning','verbal'].includes(id);
 return <svg viewBox="0 0 120 92" className="bc-island-art" aria-hidden="true">
 <ellipse cx="60" cy="76" rx="55" ry="12" fill="#a7cbb5" opacity=".4"/><path d="M8 62 20 47 53 40 91 46 111 62 91 77 55 85 24 77Z" fill="#78a98b"/><path d="M8 60 21 46 55 40 94 46 111 60 93 68 56 75 24 68Z" fill="#dcead7" stroke="#8ab196"/>
 <path d="M20 61 39 57 58 65 76 57 96 60" stroke="#c1d7bc" fill="none" strokeWidth="2"/>
 {coding?<><path d="M34 17 80 17 87 23 87 52 34 52Z" fill="#143f2b" stroke="#32684a"/><path d="M40 24H80V45H40Z" fill="#dcefdc"/><path d="M54 30 48 35 54 40M66 30 72 35 66 40" stroke="#146b43" strokeWidth="2.5" fill="none"/><path d="M25 55H96L87 60H34Z" fill="#76a886"/></>:id==='dsa'?<g stroke="#146b43" strokeWidth="2"><path d="M60 20 39 40 23 56M39 40 49 57M60 20 81 40 71 57M81 40 98 56" fill="none"/>{[[60,20],[39,40],[81,40],[23,56],[49,57],[71,57],[98,56]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={i===0?9:6} fill={i===0?'#146b43':'#edf7e7'}/>)}</g>:data?<g stroke="#146b43" strokeWidth="1.5"><path d="M37 25H83V56Q60 69 37 56Z" fill="#9ac4a5"/><ellipse cx="60" cy="25" rx="23" ry="8" fill="#e5f3de"/><path d="M37 38Q60 49 83 38M37 48Q60 59 83 48" fill="none"/></g>:logic?<g fill="#f6faf5" stroke="#146b43" strokeWidth="1.5"><path d="M37 26H56V45H37Z M58 26H77V45H58Z M37 47H56V66H37Z M58 47H77V66H58Z"/><path d="M41 35H52M46 30V40M62 35H73M41 56H52M62 53H73M62 59H73" strokeWidth="2.5"/></g>:<><path d="M38 60V29L60 15 82 29V60" fill="#b4d4b4" stroke="#146b43" strokeWidth="2"/><path d="M48 60V40H72V60" fill="#146b43"/><path d="M32 30 60 10 88 30Z" fill="#387954"/></>}
 {recommended&&<g className="bc-island-flag"><path d="M98 17V51" stroke="#146b43" strokeWidth="2"/><path d="M98 17 114 22 98 29Z" fill="#146b43"/></g>}
 {mastered&&<g><circle cx="102" cy="13" r="11" fill="#146b43" stroke="#fff" strokeWidth="2"/><path d="M97 13 100 16 107 9" stroke="white" strokeWidth="2.5" fill="none" strokeLinecap="round"/></g>}
 </svg>
}
