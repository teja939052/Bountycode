// Pinned WASM experiment: ordinary unsynchronized calls do not need rooted
// argument copies for monitor acquisition. Leave dispatch, interpreter frames,
// native/intrinsic selection, synchronization, verification and stack limits
// unchanged. The original code calls as_values before discovering that no
// monitor is required; Stack arguments allocate a Vec and materialize roots.
import {createHash} from "node:crypto";
export const DISPATCH_PATH="ristretto_vm/src/thread/execution.rs";
export const DISPATCH_SOURCE_SHA256="353486fde1f673dbab299a2865dbc5b73d09d91f38620c0f8d30c6cd683bc429";
const anchor="        let mut monitor_guard = {\n            let arguments = parameters.as_values(caller.as_ref().map(CallerFrame::state))?;";
const fast=`        let mut monitor_guard = if cfg!(target_family = "wasm")
            && !method.access_flags().contains(MethodAccessFlags::SYNCHRONIZED)
        {
            // Retain the same caller/underflow validation that as_values
            // performs, without materializing rooted Values just to discard
            // them. The caller's actual arguments stay in their original
            // storage; normal dispatch consumes them below.
            if let CallParameters::Stack(count) = &parameters {
                let call_frame = caller.as_ref().ok_or_else(|| {
                    InternalError("Missing caller for stack arguments".to_owned())
                })?;
                if call_frame.state().stack.len() < *count {
                    return Err(crate::Error::OperandStackUnderflow);
                }
            }
            MonitorGuard::default()
        } else {
            let arguments = parameters.as_values(caller.as_ref().map(CallerFrame::state))?;`;
export function patchWasmDispatchFast(source){
 if(typeof source!=="string")throw Error("Expected exact pinned dispatch source");
 const normalized=source.replace(/\r\n/g,"\n");
 if(createHash("sha256").update(normalized).digest("hex")!==DISPATCH_SOURCE_SHA256)
   throw Error("WASM dispatch patch requires the exact pinned source");
 if(normalized.split(anchor).length!==2)throw Error("WASM monitor dispatch anchor changed");
 // The else branch is the original monitor acquisition and continuation
 // handling byte-for-byte; no change to the rest of ordinary dispatch.
 const eol=source.includes("\r\n")?"\r\n":"\n";
 return source.replace(anchor.replaceAll("\n",eol),fast.replaceAll("\n",eol));
}
