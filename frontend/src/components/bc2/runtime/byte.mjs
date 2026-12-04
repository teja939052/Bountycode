export function validateScene(s){
 if(!s||typeof s.id!=='string'||typeof s.revision!=='string'||!Array.isArray(s.frames)||!s.frames.length||s.frames.length>20)throw Error('Invalid scene');
 if(typeof s.code!=='string'||s.code.length>16000)throw Error('Invalid code');
 const lines=s.code.split('\n').length;
 for(const f of s.frames){if(typeof f.narration!=='string'||!f.narration.trim()||!Array.isArray(f.lines)||f.lines.some(n=>!Number.isInteger(n)||n<1||n>lines)||!['explain','predict','reveal'].includes(f.kind))throw Error('Invalid frame');if(f.kind==='predict'&&typeof f.prompt!=='string')throw Error('Missing prompt');}
 return s;
}
export function advance(s,index,reflection=''){validateScene(s);if(!Number.isInteger(index)||index<0||index>=s.frames.length)throw Error('Invalid index');if(s.frames[index].kind==='predict'&&!reflection.trim())return index;return Math.min(index+1,s.frames.length-1);}
