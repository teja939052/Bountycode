// Version-bound compiler dependency. No student data enters this path.
const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
async function readExact(stream,size){
  const bytes=new Uint8Array(size),reader=stream.getReader();let offset=0;
  try{
    while(true){
      const {value,done}=await reader.read();if(done)break;
      if(offset+value.length>size)throw Error("SDK exceeds declared size");
      bytes.set(value,offset);offset+=value.length;
    }
    if(offset!==size)throw Error("SDK length mismatch");return bytes;
  }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
}
export async function loadVerifiedSdk(url,descriptor,fetchAsset=fetch){
  if(!descriptor||!Number.isSafeInteger(descriptor.encodedSize)||descriptor.encodedSize<1||descriptor.encodedSize>16*1024*1024||
     !Number.isSafeInteger(descriptor.rawSize)||descriptor.rawSize<1||descriptor.rawSize>32*1024*1024||
     !/^[a-f0-9]{64}$/.test(descriptor.encodedHash)||!/^[a-f0-9]{64}$/.test(descriptor.rawHash))throw Error("Unrecognized SDK descriptor");
  const response=await fetchAsset(url);if(!response.ok||!response.body)throw Error("SDK unavailable");
  const [encoded,compressed]=response.body.tee();
  const verified=readExact(encoded,descriptor.encodedSize).then(async bytes=>{
    if(await digest(bytes)!==descriptor.encodedHash)throw Error("SDK compressed integrity mismatch");
  });
  const raw=readExact(compressed.pipeThrough(new DecompressionStream("gzip")),descriptor.rawSize).then(async bytes=>{
    if(await digest(bytes)!==descriptor.rawHash)throw Error("SDK raw integrity mismatch");return bytes;
  });
  return (await Promise.all([verified,raw]))[1];
}
// Lossless parser of the original TeaVM archive. Preserve names, order and
// byte-for-byte class contents; independent arrays preserve upstream ownership.
export function visitSdkArchive(raw,expectedCount,visit){
  if(!(raw instanceof Uint8Array)||raw.length>32*1024*1024)throw Error("Invalid SDK");
  const view=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),decoder=new TextDecoder("utf-8",{fatal:true});
  let offset=0,count=0;const seen=new Set();
  while(offset<raw.length){
    if(offset+2>raw.length)throw Error("Truncated SDK name");
    const length=view.getUint16(offset);offset+=2;
    if(length<1||length>32767||offset+length+4>raw.length)throw Error("Invalid SDK name");
    const name=decoder.decode(raw.subarray(offset,offset+length));offset+=length;
    if(!/^[A-Za-z0-9_$./-]+\.class$/.test(name)||name.split("/").some(p=>!p||p==="."||p==="..")||seen.has(name))
      throw Error("Invalid SDK class name");
    const size=view.getUint32(offset);offset+=4;
    if(size<8||offset+size>raw.length||view.getUint32(offset)!==0xcafebabe||view.getUint16(offset+4)!==0||view.getUint16(offset+6)!==65)
      throw Error("Invalid SDK class");
    seen.add(name);count++;if(count>expectedCount)throw Error("Unexpected SDK count");
    const data=new Int8Array(size);data.set(raw.subarray(offset,offset+size));
    visit(name,data);offset+=size;
  }
  if(count!==expectedCount)throw Error("SDK count mismatch");
}
