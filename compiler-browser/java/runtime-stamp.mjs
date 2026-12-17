// Match exact runner bytes to an existing build stamp. This is not a
// substitute for package integrity verification or browser certification.
const anchor="    if request.action == Action::Jshell {\n        if request.language != Language::Java {";
const guard="    if request.action == Action::Jshell && !std::path::Path::new(\"/jdk/browser-jshell.jar\").is_file() {\n        return Err(\"JShell is not included in this BountyForge runtime\".into());\n    }\n";
export function addNoJshellGuard(source) {
  const lf=source.replace(/\r\n/g,"\n");
  if(lf.includes(guard))return source;
  if(lf.split(anchor).length!==2)throw Error("Unexpected JShell guard anchor");
  // Preserve the original line ending bytes outside the inserted block.
  const eol=source.includes("\r\n")?"\r\n":"\n";
  return source.replace(anchor.replaceAll("\n",eol),(guard+anchor).replaceAll("\n",eol));
}
export function matchCachedRunner(bytes,stamp,hashRunner,{allowGuard=true}={}) {
  if(!/^[a-f0-9]{64}$/.test(stamp))return null;
  const source=bytes.toString("utf8");
  const candidates=[["original",source]];
  if(allowGuard) {
    try {candidates.push(["compile-run-only guard",addNoJshellGuard(source)]);} catch {}
  }
  for(const [name,text] of candidates) {
    const lf=text.replace(/\r\n/g,"\n");
    for(const [variant,value] of [[name,text],[name+" LF",lf],[name+" CRLF",lf.replaceAll("\n","\r\n")]]) {
      const candidate=Buffer.from(value,"utf8");
      if(hashRunner(candidate)===stamp)return {variant,bytes:candidate};
    }
  }
  return null;
}
