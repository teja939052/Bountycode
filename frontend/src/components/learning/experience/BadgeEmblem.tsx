import {useId} from 'react';
export type EmblemKind='voyage'|'momentum'|'navigator'|'commitment'|'growth'|'century'|'legacy';
const kinds:Record<string,EmblemKind>={first_day:'voyage',streak_3:'momentum',streak_7:'navigator',streak_30:'commitment',active_30:'growth',active_100:'century',first_steps:'voyage',streak_starter:'momentum'};
export function emblemKind(id:string):EmblemKind{return kinds[id]??'legacy'}
export default function BadgeEmblem({id,earned=true,className=''}:{id:string;earned?:boolean;className?:string}){
 const uid=useId().replace(/:/g,'');const kind=emblemKind(id);const metal='url(#'+uid+'m)',gem='url(#'+uid+'g)';
 const shell:Record<EmblemKind,string>={voyage:'M60 5 105 30 105 86 60 116 15 86 15 30Z',momentum:'M60 7 80 25 111 30 99 60 111 87 80 94 60 113 40 94 9 87 21 60 9 30 40 25Z',navigator:'M60 4 73 31 104 16 89 47 116 60 89 73 104 104 73 89 60 116 47 89 16 104 31 73 4 60 31 47 16 16 47 31Z',commitment:'M60 5C76 21 91 23 108 25V63Q108 98 60 116 12 98 12 63V25Q43 23 60 5Z',growth:'M60 8 105 17 112 62 89 103 60 114 31 103 8 62 15 17Z',century:'M60 3 75 16 96 12 100 33 117 45 109 65 117 85 96 92 86 112 64 106 44 117 31 100 10 98 13 76 3 58 15 40 14 20 36 19Z',legacy:'M60 6 107 32 107 87 60 113 13 87 13 32Z'};
 return <svg viewBox="0 0 120 132" aria-hidden="true" className={'bc-emblem '+(earned?'bc-emblem-earned':'bc-emblem-locked')+' '+className}>
 <defs><linearGradient id={uid+'m'} x1="0" y1="0" x2=".8" y2="1"><stop stopColor="#e3f4cf"/><stop offset=".38" stopColor="#91c9a0"/><stop offset=".7" stopColor="#397b50"/><stop offset="1" stopColor="#d4e8ba"/></linearGradient><linearGradient id={uid+'g'} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#387c52"/><stop offset=".55" stopColor="#135336"/><stop offset="1" stopColor="#092c20"/></linearGradient></defs>
 <ellipse cx="60" cy="122" rx="34" ry="5" fill="#163d29" opacity=".13"/>
 <path d={shell[kind]} fill="#163b28" transform="translate(0 3)"/><path d={shell[kind]} fill={metal} stroke="#376a48" strokeWidth="1.3"/>
 <path d={shell[kind]} transform="translate(60 60) scale(.83) translate(-60 -60)" fill={gem} stroke="#e0f0d4" strokeWidth="1.3"/>
 <g fill="#dceecb" stroke="#a6d4a7" strokeLinejoin="round" strokeLinecap="round">
 {kind==='voyage'&&<><path d="M31 72H89L76 87H45Z" strokeWidth="2"/><path d="M59 28V69M56 31 30 65H56Z M63 40 87 65H63Z" strokeWidth="2"/><path d="M29 93Q45 86 60 93T91 93" fill="none" strokeWidth="3"/></>}
 {kind==='momentum'&&<><path d="M66 23 32 66H53L46 96 91 49H68L77 23Z" strokeWidth="2"/><path d="M27 42 39 31M83 92 94 80" fill="none" strokeWidth="3"/></>}
 {kind==='navigator'&&<><circle cx="60" cy="60" r="29" fill="none" strokeWidth="2"/><path d="M74 28 68 68 46 92 52 52Z"/><path d="M74 28 60 60 52 52Z" fill="#fff"/><circle cx="60" cy="60" r="4" fill="#173c28"/></>}
 {kind==='commitment'&&<><path d="M60 23C72 44 51 47 70 61 76 54 79 48 78 43 102 76 76 95 60 95 37 95 26 77 39 57 45 48 52 42 60 23Z"/><path d="M60 60C66 72 73 76 67 84Q60 94 52 83C47 76 54 70 60 60Z" fill="#246a44"/></>}
 {kind==='growth'&&<><path d="M60 91V38M60 65Q29 65 28 38 57 35 60 65ZM60 51Q62 25 90 26 91 51 60 51ZM60 81Q34 83 30 62 51 59 60 81ZM60 73Q66 51 89 55 89 76 60 73Z" strokeWidth="2"/><path d="M43 93H77" fill="none" strokeWidth="4"/></>}
 {kind==='century'&&<><path d="M30 80 23 45 44 57 60 30 76 57 97 45 90 80Z"/><path d="M34 85H86V91H34Z"/><path d="M24 96 15 89M96 96 105 89" fill="none" strokeWidth="3"/><circle cx="60" cy="66" r="7" fill="#16472f" stroke="#f1f8de"/></>}
 {kind==='legacy'&&<path d="M60 29 70 49 92 52 76 68 80 90 60 79 40 90 44 68 28 52 50 49Z"/>}
 </g><path d="M31 25 44 18M90 90 79 99" stroke="white" opacity=".6" strokeWidth="2" strokeLinecap="round" fill="none"/>
 </svg>
}
