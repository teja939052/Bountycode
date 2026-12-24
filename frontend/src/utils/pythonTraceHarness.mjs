// Opt-in instrumented Python practice in the existing isolated browser runtime.
// Guest code may alter instrumentation; never use this channel for grading or mastery.
const marker="BOUNTY_PY_TRACE_V1:";
export function buildPythonTraceProgram(code,nonce){
 if(typeof code!=="string"||!code.trim()||code.length>20000||code.split("\n").length>500||!/^[a-f0-9]{32}$/.test(nonce))throw Error("Source or trace identifier exceeds inspection limits.");
 const bytes=new TextEncoder().encode(code);
 const encoded=btoa(Array.from(bytes,b=>String.fromCharCode(b)).join(""));
 return "import base64 as _bc64\n_bc_source = _bc64.b64decode('"+encoded+"').decode('utf-8')\n_bc_nonce = '"+nonce+"'\n"+PYTHON;
}
const PYTHON = String.raw`
import sys as _bc_sys
import json as _bc_json
import builtins as _bc_b
_bc_original_stdout = _bc_sys.stdout
_bc_original_stderr = _bc_sys.stderr
_bc_events = []
_bc_truncated = False
_bc_output_truncated = False
_bc_error = None
_bc_filename = "<bountycode-student>"
class _BCBuffer:
    def __init__(self):
        self.parts = []
        self.length = 0
    def write(self, value):
        global _bc_output_truncated
        remaining = max(0, 3000 - self.length)
        if len(value) > remaining:
            _bc_output_truncated = True
        if remaining:
            self.parts.append(value[:remaining])
            self.length += min(len(value), remaining)
        return len(value)
    def flush(self):
        pass
    def isatty(self):
        return False
    def text(self):
        return "".join(self.parts)
_bc_out, _bc_err = _BCBuffer(), _BCBuffer()
def _bc_scalar(v):
    t = type(v)
    if t is str:
        return repr(v[:64])[:80]
    if t is int:
        return str(v) if v.bit_length() <= 200 else "<large integer>"
    if t is float or t is bool or v is None:
        return repr(v)
    if t is list or t is tuple:
        # No recursive repr or custom user methods.
        values = []
        for x in v[:6]:
            values.append(_bc_scalar(x) if type(x) in (str, int, float, bool, type(None)) else "<object>")
        return (("[" if t is list else "(") + ", ".join(values) + (", ..." if len(v)>6 else "") + ("]" if t is list else ")"))[:80]
    return "<object>"
def _bc_trace(frame, event, arg):
    global _bc_truncated
    if frame.f_code.co_filename != _bc_filename:
        return None
    if event not in ("line", "return", "exception"):
        return _bc_trace
    if len(_bc_events) >= 80:
        _bc_truncated = True
        return None
    variables = {}
    for key, value in frame.f_locals.items():
        if key.startswith("__") or len(key)>64:
            continue
        variables[key] = _bc_scalar(value)
        if len(variables)>=5:
            break
    _bc_events.append({"line":frame.f_lineno, "event":event,
        "scope":frame.f_code.co_name[:64], "variables":variables})
    return _bc_trace
try:
    _bc_compiled = compile(_bc_source, _bc_filename, "exec")
    _bc_sys.stdout, _bc_sys.stderr = _bc_out, _bc_err
    _bc_sys.settrace(_bc_trace)
    try:
        exec(_bc_compiled, {"__name__":"__main__", "__builtins__":_bc_b})
    finally:
        _bc_sys.settrace(None)
except BaseException as _bc_exc:
    _bc_error = type(_bc_exc).__name__[:80]
finally:
    _bc_sys.settrace(None)
    _bc_sys.stdout, _bc_sys.stderr = _bc_original_stdout, _bc_original_stderr
_bc_payload = {"nonce":_bc_nonce, "events":_bc_events, "stdout":_bc_out.text(),
    "stderr":_bc_err.text(), "error":_bc_error, "truncated":_bc_truncated,
    "output_truncated":_bc_output_truncated}
_bc_raw = _bc_json.dumps(_bc_payload, ensure_ascii=True, separators=(",",":"))
while len(_bc_raw) > 60000 and _bc_payload["events"]:
    _bc_payload["events"].pop()
    _bc_payload["truncated"] = True
    _bc_raw = _bc_json.dumps(_bc_payload, ensure_ascii=True, separators=(",",":"))
if len(_bc_raw) <= 60000:
    _bc_original_stdout.write("BOUNTY_PY_TRACE_V1:" + _bc_raw + "\n")
`;
export function parsePythonTrace(result,nonce,lineCount){
 const unavailable=error=>({success:false,source:"unavailable",execution_verified:false,steps:[],error});
 if(result?.source!=="browser-practice"||result.verified!==false||result.success!==true||result.output_truncated!==false||typeof result.stdout!=="string")return unavailable("Instrumented browser run did not return a complete envelope.");
 const raw=result.stdout.trim();
 if(!raw.startsWith(marker)||raw.length>61000)return unavailable("Instrumented trace envelope is missing.");
 let p;try{p=JSON.parse(raw.slice(marker.length));}catch{return unavailable("Invalid instrumented trace envelope.");}
 if(!p||p.nonce!==nonce||typeof p.truncated!=="boolean"||typeof p.output_truncated!=="boolean"||typeof p.stdout!=="string"||p.stdout.length>3000||typeof p.stderr!=="string"||p.stderr.length>3000||!(p.error===null||typeof p.error==="string"&&p.error.length<=80)||!Array.isArray(p.events)||p.events.length<1||p.events.length>80)return unavailable("Instrumented run returned no usable events.");
 const steps=[];
 for(const e of p.events){
  if(!e||!Number.isSafeInteger(e.line)||e.line<1||e.line>lineCount||!["line","return","exception"].includes(e.event)||typeof e.scope!=="string"||!e.scope||e.scope.length>64||!e.variables||typeof e.variables!=="object"||Array.isArray(e.variables))return unavailable("Invalid observed event.");
  const vars=Object.entries(e.variables);
  if(vars.length>5||vars.some(([k,v])=>!k||k.length>64||typeof v!=="string"||v.length>80))return unavailable("Invalid observed local values.");
  steps.push({line:e.line,observed_event:e.event,scope:e.scope,action:e.event==="line"?"Before line executes":e.event==="return"?"Frame exit event":"Exception event",explanation:"Scope: "+e.scope+". Captured by the instrumented browser run; not independent evidence.",variables:Object.fromEntries(vars)});
 }
 return {success:true,source:"browser_instrumented",execution_verified:false,steps,stdout:p.stdout,
  truncated:p.truncated||p.output_truncated,guest_error:p.error,guest_stderr:p.stderr,output_truncated:p.output_truncated,message:"Instrumented Python practice. Line events show state before execution; instrumentation can change behavior and is not tamper-proof."};
}
