// Only fixed practice toolchain flags + guarded standard library headers.
// This function is embedded verbatim into the pinned BrowserCC patch; keep
// it self-contained and reject any ambiguous preprocessing or extra files.
export function practicePchCandidate(source,fileName,flags,extraFiles) {
  if(fileName!=="main.cpp"||extraFiles!=null||typeof source!=="string"||source.length>120000||
     JSON.stringify(flags)!==JSON.stringify(["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]))return null;
  if(/\\\r?\n|\?\?\/|\?\?=|%:|\b__(?:BASE_FILE|FILE|LINE|COUNTER|INCLUDE_LEVEL|DATE|TIME|TIMESTAMP)__\b/.test(source))return null;
  const allowed=new Set(["iostream","vector","algorithm","string","array","deque","queue","stack","map","set","unordered_map","unordered_set","numeric","limits","utility","tuple","cmath","cstdint","cstddef"]);
  const lines=source.replace(/\r\n/g,"\n").split("\n");
  const headers=[];
  let body=false;
  for(const raw of lines){
    const line=raw.trim();
    if(body){
      // No conditional/macro/late includes, even in unusual formatting.
      if(line.includes("#"))return null;
      continue;
    }
    if(!line||line.startsWith("//"))continue;
    const match=line.match(/^#include\s*<([a-z_]+)>$/);
    if(match){
      if(!allowed.has(match[1])||headers.includes(match[1])||headers.length>=12)return null;
      headers.push(match[1]);continue;
    }
    if(line.includes("#"))return null;
    body=true;
  }
  if(!headers.length||!body)return null;
  return {key:JSON.stringify(headers),source:headers.map(header=>"#include <"+header+">").join("\n")+"\n"};
}
