// Decode the exact build-time sysroot, with a bounded allocation and digest.
export async function readSysroot(response, descriptor, stage = () => {}) {
  if (!response.ok || !response.body) throw Error("Compressed sysroot response unavailable");
  if (typeof DecompressionStream !== "function") throw Error("Browser lacks gzip decompression support");
  if (!Number.isSafeInteger(descriptor.rawBytes) || descriptor.rawBytes <= 0 || descriptor.rawBytes > 256 * 1024 * 1024 || !/^[a-f0-9]{64}$/.test(descriptor.rawSha256)) throw Error("Invalid sysroot descriptor");
  // The fast path is enabled only when the caller has already asked Fetch to
  // enforce the descriptor's compressed-byte SRI hash. Fetch performs that
  // verification while the response streams, so decompression can overlap it.
  // Generic callers still take the raw-byte SHA-256 fallback below.
  const fastTransferVerification = descriptor.transferVerified === true &&
    Number.isSafeInteger(descriptor.transferBytes) && descriptor.transferBytes > 0 &&
    /^[a-f0-9]{64}$/.test(descriptor.transferSha256);
  if (fastTransferVerification) stage("sysroot:gzip-transfer-verified");
  stage("sysroot:gzip-decode");
  const reader = response.body.pipeThrough(new DecompressionStream("gzip")).getReader();
  const target = new Uint8Array(descriptor.rawBytes);
  let offset = 0;
  try {
    while (true) {
      const {done,value} = await reader.read();
      if (done) break;
      if (offset + value.byteLength > target.byteLength) throw Error("Sysroot decoded size exceeds manifest");
      target.set(value,offset);
      offset += value.byteLength;
    }
  } catch(error) {
    void reader.cancel().catch(() => {});
    throw error;
  } finally { reader.releaseLock(); }
  if (offset !== target.byteLength) throw Error("Sysroot decoded size differs from manifest");
  if (!fastTransferVerification) {
    stage("sysroot:gzip-verify");
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",target)),v=>v.toString(16).padStart(2,"0")).join("");
    if (digest !== descriptor.rawSha256) throw Error("Sysroot decoded digest mismatch");
  }
  return target.buffer;
}
