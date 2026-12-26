// In-memory only. Byte budget covers the actual compiled guest binaries, not engine memory.
export function validProgram(bytes) {
 return bytes instanceof Uint8Array&&bytes.length>=8&&bytes.length<=8*1024*1024&&bytes[0]===0&&bytes[1]===97&&bytes[2]===115&&bytes[3]===109&&bytes[4]===1&&bytes[5]===0&&bytes[6]===0&&bytes[7]===0;
}
export function createProgramCache(maxEntries=4,maxBytes=8*1024*1024) {
 const entries=new Map();let size=0;
 return {
  get(language,source,mode="normal") {
   const key=JSON.stringify([language,mode,source]),entry=entries.get(key);
   if(!entry)return null;
   entries.delete(key);entries.set(key,entry);
   return entry.slice();
  },
  put(language,source,bytes,mode="normal") {
   if(!validProgram(bytes)||bytes.length>maxBytes)return false;
   const key=JSON.stringify([language,mode,source]),old=entries.get(key);
   if(old){size-=old.length;entries.delete(key);}
   const copy=bytes.slice();entries.set(key,copy);size+=copy.length;
   while(entries.size>maxEntries||size>maxBytes){const first=entries.keys().next().value;size-=entries.get(first).length;entries.delete(first);}
   return true;
  },
  clear(){entries.clear();size=0;}
 };
}
