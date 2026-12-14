import {readFileSync,writeFileSync,unlinkSync} from "node:fs";
import {gzipSync} from "node:zlib";
import {createHash} from "node:crypto";
import {join} from "node:path";
export function packSysroot(directory) {
  const raw = readFileSync(join(directory,"sysroot.tar"));
  if (!raw.length || raw.length > 256*1024*1024) throw Error("Unsupported sysroot size");
  const zipped = gzipSync(raw,{level:6});
  if (zipped.length >= raw.length * 0.85) throw Error("Gzip profile rejected: less than 15% transfer savings");
  // A .bin suffix prevents automatic HTTP Content-Encoding handling.
  const rawSha256 = createHash("sha256").update(raw).digest("hex");
  const file = "sysroot-"+rawSha256.slice(0,20)+".gzip.bin";
  const descriptor = {file,rawBytes:raw.length,rawSha256,transferBytes:zipped.length,transferSha256:createHash("sha256").update(zipped).digest("hex")};
  writeFileSync(join(directory,file),zipped,{flag:"wx"});
  unlinkSync(join(directory,"sysroot.tar"));
  console.log("BrowserCC sysroot gzip profile:",JSON.stringify(descriptor));
  return descriptor;
}
