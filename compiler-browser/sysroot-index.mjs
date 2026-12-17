// Keep archive metadata only. Every compiler and linker gets its own FS and
// its own file bytes. The retained verified archive is never exposed to a FS.
export function createSysrootInstaller(fallback) {
  const indexes=new WeakMap();
  const decoder=new TextDecoder("utf-8");
  function index(tar){
    const bytes=new Uint8Array(tar),files=[];
    let offset=0;
    while(offset+512<=bytes.length){
      const name=decoder.decode(bytes.subarray(offset,offset+100)).replace(/\0.*$/,"");
      if(!name)break;
      const sizeText=decoder.decode(bytes.subarray(offset+124,offset+136)).replace(/\0.*$/,"").trim();
      if(sizeText&&!/^[0-7]+$/.test(sizeText))throw Error("Unsupported tar size");
      const size=parseInt(sizeText,8)||0;
      const start=offset+512,end=start+size;
      if(!Number.isSafeInteger(size)||end>bytes.length)throw Error("Invalid sysroot archive");
      if(!name.endsWith("/"))files.push({name,dir:name.split("/").slice(0,-1).join("/"),start,end});
      offset=start+Math.ceil(size/512)*512;
    }
    return files;
  }
  return function install(module,tar,extraFiles,options){
    // Preserve upstream behavior for nonstandard archive/extra-file requests.
    if(extraFiles!=null||!(tar instanceof ArrayBuffer))return fallback(module,tar,extraFiles);
    const prefix=typeof options?.prefix === "string" ? options.prefix : null;
    const prefixes=Array.isArray(options?.prefixes)
      ? options.prefixes.filter(value => typeof value === "string" && value.length > 0)
      : [];
    let files=indexes.get(tar);
    if(!files){
      try{files=index(tar);}catch{return fallback(module,tar,extraFiles);}
      indexes.set(tar,files);
    }
    const bytes=new Uint8Array(tar),dirs=new Set();
    for(const file of files){
      if((prefix && !file.name.startsWith(prefix)) ||
         (prefixes.length && !prefixes.some(value => file.name.startsWith(value))))continue;
      if(!dirs.has(file.dir)){
        if(!module.FS.analyzePath(file.dir).exists)module.FS.mkdirTree(file.dir);
        dirs.add(file.dir);
      }
      // Keep each virtual filesystem's file bytes independent from the
      // retained archive and from every other compiler instance.
      module.FS.writeFile(file.name,bytes.slice(file.start,file.end));
    }
  };
}
