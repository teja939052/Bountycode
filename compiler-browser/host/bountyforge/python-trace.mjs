import {terminalRuntimeTrace} from "./runtime-trace.mjs";

export const PYTHON_TRACE_LIMIT=256;
// Real CPython/Pyodide callbacks. A line callback happens before the line
// executes. Local snapshots are observations at that boundary, not writes
// attributed to the line. Frame IDs denote observed activations, including
// generator resumes; they do not claim a complete VM stack.
export const PYTHON_TRACE_SETUP=`
import sys as __bf_sys
import json as __bf_json
__bf_trace_events = []
__bf_trace_activations = {}
__bf_trace_next_id = 0
__bf_trace_truncated = False
def __bf_trace_text(value):
    global __bf_trace_truncated
    t = type(value)
    if value is None or t is bool:
        return str(value)
    if t is int:
        if value.bit_length() > 512:
            __bf_trace_truncated = True
            return '<large int>'
        return str(value)
    if t is float:
        return str(value)
    if t is str:
        if len(value) > 200:
            __bf_trace_truncated = True
        return value[:200]
    if t is list or t is tuple:
        if len(value) > 8:
            __bf_trace_truncated = True
        # Never recursively traverse guest objects or call custom repr.
        parts = []
        for item in value[:8]:
            if type(item) is str or type(item) is int or type(item) is float or type(item) is bool or item is None:
                parts.append(__bf_trace_text(item))
            else:
                parts.append('<object>')
        text = __bf_json.dumps(parts, ensure_ascii=True)
        if len(text) > 200:
            __bf_trace_truncated = True
        return text[:200]
    return '<object>'
def __bf_trace_emit(kind, line, label, payload):
    global __bf_trace_truncated
    if len(__bf_trace_events) >= ${PYTHON_TRACE_LIMIT}:
        __bf_trace_truncated = True
        return False
    record = {'kind':kind, 'label':label, 'payload':payload}
    if line > 0:
        record['line'] = line
    __bf_trace_events.append(record)
    return True
def __bf_trace(frame, event, arg):
    global __bf_trace_next_id, __bf_trace_truncated
    if frame.f_code.co_filename != '<student>':
        return None
    if len(__bf_trace_events) >= ${PYTHON_TRACE_LIMIT}:
        __bf_trace_truncated = True
        __bf_trace_activations.clear()
        __bf_sys.settrace(None)
        return None
    identity = id(frame)
    if event == 'call' or identity not in __bf_trace_activations:
        __bf_trace_next_id += 1
        __bf_trace_activations[identity] = ('activation-' + str(__bf_trace_next_id), {})
    activation, previous = __bf_trace_activations[identity]
    line = int(frame.f_lineno)
    function = frame.f_code.co_name[:80]
    base = {'frame':activation, 'function':function}
    phase = {'call':'call-or-resume', 'line':'line-before', 'return':'return-or-yield', 'exception':'exception-event'}.get(event)
    if phase is None:
        return __bf_trace
    title = {
        'call':'Call/resume callback: ' + function,
        'line':'Reached line ' + str(line) + ' (before execution)',
        'return':'Return/yield callback: ' + function,
        'exception':'Exception callback (possibly handled)',
    }[event]
    if not __bf_trace_emit('call' if event == 'call' else 'operation', line, title, dict(base, phase=phase)):
        return None
    current = {}
    for name, value in frame.f_locals.items():
        if type(name) is not str or name in ('__builtins__', '__name__') or name.startswith('__bf_'):
            continue
        if len(current) >= 16 or len(name) > 80:
            __bf_trace_truncated = True
            continue
        current[name] = __bf_trace_text(value)
    for name, value in current.items():
        if name not in previous or previous[name] != value:
            if not __bf_trace_emit('operation', line, 'Observed local value: ' + name, dict(base, phase='local-observation', name=name, value=value)):
                return None
    for name in previous:
        if name not in current and not __bf_trace_truncated:
            if not __bf_trace_emit('operation', line, 'Local no longer present: ' + name, dict(base, phase='local-removed', name=name)):
                return None
    if event == 'return':
        __bf_trace_activations.pop(identity, None)
    else:
        __bf_trace_activations[identity] = (activation, current)
    return __bf_trace
__bf_sys.settrace(__bf_trace)
`;

// Terminal output/diagnostics are captured streams, not attributed to any
// particular line. Preserve the protocol, and mark every clipped event prefix.
export function projectPythonTrace({raw,traceTruncated=false,stdout="",stderr="",exitCode=0,executionMs=0,outputTruncated=false}) {
 const terminal=terminalRuntimeTrace({language:"python",stdout,stderr,exitCode,executionMs,truncated:outputTruncated});
 let parsed;
 try{parsed=JSON.parse(raw);}catch{return {...terminal,complete:false,truncated:true};}
 if(!Array.isArray(parsed))return {...terminal,complete:false,truncated:true};
 const supported=new Set(["call","operation"]);
 const events=[];
 for(const event of parsed.slice(0,PYTHON_TRACE_LIMIT)){
  if(!event||!supported.has(event.kind)||(event.line!==undefined&&(!Number.isSafeInteger(event.line)||event.line<1))||typeof event.label!=="string"||
   !event.payload||typeof event.payload!=="object"||Array.isArray(event.payload)||
   typeof event.payload.frame!=="string"||typeof event.payload.function!=="string"||typeof event.payload.phase!=="string")
   return {...terminal,complete:false,truncated:true};
  events.push({id:`runtime-python-full-${events.length}`,kind:event.kind,...(event.line!==undefined?{line:event.line}:{}),label:event.label,evidence:"runtime-trace",payload:event.payload});
 }
 const merged=[...events,...terminal.events];
 const truncated=traceTruncated||parsed.length>PYTHON_TRACE_LIMIT||terminal.truncated||merged.length>PYTHON_TRACE_LIMIT;
 return {...terminal,events:merged.slice(0,PYTHON_TRACE_LIMIT),complete:!truncated,truncated};
}
