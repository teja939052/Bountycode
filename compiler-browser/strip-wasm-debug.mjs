// Strip only DWARF custom sections, not executable or target feature sections.
import assert from "node:assert/strict";
export function stripWasmDebug(bytes){
  assert(WebAssembly.validate(bytes),"invalid input module");
  const parts=[bytes.subarray(0,8)];
  function leb(offset){
    let value=0;
    for(let shift=0;shift<=28;shift+=7){
      assert(offset<bytes.length);
      const b=bytes[offset++];value+=(b&127)*2**shift;
      if(!(b&128)){assert(value<=0xffffffff);return [value,offset];}
    }
    throw Error("Invalid LEB128");
  }
  for(let i=8;i<bytes.length;){
    const start=i,id=bytes[i++],[size,body]=leb(i);
    const end=body+size;assert(end<=bytes.length);
    let strip=false;
    if(id===0){
      const [length,name]=leb(body);assert(name+length<=end);
      strip=new TextDecoder().decode(bytes.subarray(name,name+length)).startsWith(".debug_");
    }
    if(!strip)parts.push(bytes.subarray(start,end));
    i=end;
  }
  const result=Buffer.concat(parts);assert(WebAssembly.validate(result));
  return result;
}
