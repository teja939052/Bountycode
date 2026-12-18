import {readFileSync,writeFileSync,unlinkSync} from "node:fs";
import {gzipSync} from "node:zlib";
import {createHash} from "node:crypto";
import {join} from "node:path";
const DEFAULT_CHUNK_BYTES = 1536 * 1024;
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

// Pages already serves the large Clang/LLD assets as parallel, immutable
// chunks.  Keep the sysroot on the same delivery path: one compressed response
// was observed taking 37s on the staging route even though it is only 5.8 MiB.
// The chunks are still reassembled and verified as one exact gzip stream before
// decompression, so this changes delivery concurrency only, not compiler data.
export function splitSysrootTransfer(directory, descriptor, chunkBytes = DEFAULT_CHUNK_BYTES) {
  if (!descriptor || typeof descriptor.file !== "string" || !Number.isSafeInteger(descriptor.transferBytes) ||
      !/^[a-f0-9]{64}$/.test(descriptor.transferSha256) || !Number.isSafeInteger(chunkBytes) ||
      chunkBytes < 256 * 1024 || chunkBytes > 16 * 1024 * 1024) throw Error("Invalid sysroot transfer descriptor");
  const source = join(directory, descriptor.file);
  const compressed = readFileSync(source);
  if (compressed.length !== descriptor.transferBytes || hash(compressed) !== descriptor.transferSha256)
    throw Error("Existing sysroot transfer failed integrity verification");
  const count = Math.ceil(compressed.length / chunkBytes);
  const chunks = [];
  for (let index = 0; index < count; index++) {
    const bytes = compressed.subarray(index * chunkBytes, Math.min(compressed.length, (index + 1) * chunkBytes));
    const sha256 = hash(bytes);
    const file = `sysroot-${descriptor.rawSha256.slice(0, 20)}-${index + 1}of${count}-${sha256.slice(0, 16)}.gzip.bin`;
    writeFileSync(join(directory, file), bytes, {flag: "wx"});
    chunks.push({file, bytes: bytes.length, sha256});
  }
  unlinkSync(source);
  return {...descriptor, file: null, chunks, chunkBytes};
}

export function packSysroot(directory, {chunkBytes = DEFAULT_CHUNK_BYTES} = {}) {
  const raw = readFileSync(join(directory,"sysroot.tar"));
  if (!raw.length || raw.length > 256*1024*1024) throw Error("Unsupported sysroot size");
  const zipped = gzipSync(raw,{level:6});
  if (zipped.length >= raw.length * 0.85) throw Error("Gzip profile rejected: less than 15% transfer savings");
  // A .bin suffix prevents automatic HTTP Content-Encoding handling.
  const rawSha256 = hash(raw);
  const file = "sysroot-"+rawSha256.slice(0,20)+".gzip.bin";
  const descriptor = {file,rawBytes:raw.length,rawSha256,transferBytes:zipped.length,transferSha256:hash(zipped)};
  writeFileSync(join(directory,file),zipped,{flag:"wx"});
  unlinkSync(join(directory,"sysroot.tar"));
  const chunked = splitSysrootTransfer(directory, descriptor, chunkBytes);
  console.log("BrowserCC sysroot gzip/chunk profile:",JSON.stringify(chunked));
  return chunked;
}
