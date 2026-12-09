import {useId} from 'react';
import './guideCreature.css';
export default function GuideCreature({state='idle',className=''}:{state?:'idle'|'speaking'|'thinking'|'success';className?:string}){
 const id=useId().replace(/:/g,'');
 return <svg viewBox="0 0 160 152" className={'bc-guide-creature '+className} data-state={state} aria-hidden="true">
 <defs><linearGradient id={id+'feathers'} x1="0" y1="0" x2=".8" y2="1"><stop stopColor="#639678"/><stop offset=".6" stopColor="#28583e"/><stop offset="1" stopColor="#183e2e"/></linearGradient><linearGradient id={id+'chest'} x1="0" y1="0" x2="0" y2="1"><stop stopColor="#f8f5e7"/><stop offset="1" stopColor="#d8dfc5"/></linearGradient></defs>
 <ellipse cx="77" cy="137" rx="42" ry="6" fill="#173c28" opacity=".13"/>
 <g className="bc-guide-body"><path d="M45 93 20 128 58 119 83 129 80 99Z" fill="#214c38" stroke="#173c28" strokeWidth="1.5"/><path d="M47 119 34 125M58 111 48 123" stroke="#94b298" strokeWidth="2" fill="none"/>
 <path d="M68 63C37 60 25 88 39 111 52 132 91 132 112 108 124 90 104 67 94 63Z" fill={'url(#'+id+'feathers)'} stroke="#214c38" strokeWidth="2"/>
 <path d="M83 76C62 69 53 88 60 109 70 128 94 124 108 104 116 92 103 79 83 76Z" fill={'url(#'+id+'chest)'}/>
 <path d="M45 78C30 83 36 108 51 117 65 110 77 92 68 80Z" fill="#376b4b" stroke="#234b36" strokeWidth="1.7"/><path d="M43 91Q54 94 60 86M43 100Q54 103 59 94M48 109 57 102" fill="none" stroke="#a5bca0" strokeWidth="2" strokeLinecap="round"/>
 <path d="M70 122V132M89 122V132M63 134H77M82 134H96" stroke="#66764e" strokeWidth="3" strokeLinecap="round"/>
 <g className="bc-guide-head"><path d="M59 29Q82 9 108 23 128 34 123 57 117 80 91 85 60 87 48 65 37 43 59 29Z" fill={'url(#'+id+'feathers)'} stroke="#214c38" strokeWidth="2"/>
 <path d="M60 34Q83 25 97 41 110 29 119 45 124 61 109 73 94 85 77 75 57 70 56 51Z" fill={'url(#'+id+'chest)'}/>
 <path d="M60 49Q72 38 88 49L80 54 67 54Z M99 47Q110 40 119 48L112 54 101 53Z" fill="#2a533d"/>
 <g className="bc-guide-eyes"><ellipse cx="77" cy="53" rx="6.5" ry="8.5" fill="#142a20"/><ellipse cx="110" cy="53" rx="5" ry="7.5" fill="#142a20"/><circle cx="75" cy="50" r="2" fill="white"/><circle cx="109" cy="50" r="1.7" fill="white"/></g>
 <path d="M92 52 106 60 96 69 86 62Z" fill="#8da15c" stroke="#455c38" strokeWidth="1.4"/>
 <path className="bc-guide-beak" d={state==='speaking'?'M88 63Q99 66 103 62L97 73Z':'M88 63Q96 67 103 62L97 67Z'} fill="#566a43" stroke="#455c38"/>
 <path d="M69 74 64 68M81 79 78 73M105 75 108 70" stroke="#628166" strokeWidth="1.6" strokeLinecap="round"/>
 </g></g>
 {state==='success'&&<g fill="#478459"><path d="M133 15 136 24 145 27 136 30 133 39 130 30 121 27 130 24Z"/><circle cx="143" cy="47" r="2.5"/></g>}
 </svg>
}
