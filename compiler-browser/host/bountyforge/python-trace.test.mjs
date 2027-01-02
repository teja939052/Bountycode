import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {PYTHON_TRACE_SETUP,projectPythonTrace} from "./python-trace.mjs";
import {normalizeRuntimeTrace} from "../../../frontend/src/utils/runtimeEvidence.mjs";

function execute(source){
 const wrapper=`
import sys,io,contextlib,json
source = sys.stdin.read()
out = io.StringIO()
err = io.StringIO()
status = 0
${PYTHON_TRACE_SETUP}
try:
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        exec(compile(source, '<student>', 'exec'), {'__name__':'__main__'})
except Exception as error:
    status = 1
    err.write(type(error).__name__)
finally:
    sys.settrace(None)
print(json.dumps({'raw':json.dumps(__bf_trace_events,allow_nan=False),'traceTruncated':__bf_trace_truncated,'stdout':out.getvalue(),'stderr':err.getvalue(),'exitCode':status},allow_nan=False))
`;
 const process=spawnSync("python3",["-c",wrapper],{input:source,encoding:"utf8",timeout:5000});
 assert.equal(process.status,0,process.stderr);
 const response=JSON.parse(process.stdout),trace=projectPythonTrace(response);
 return {response,trace};
}
const locals=t=>t.events.filter(e=>e.payload?.phase==="local-observation");
test("native Python line callbacks precede statements, locals are observed, and output has no guessed line",()=>{
 const source="total = 0\ntotal += 3\nprint(total)\n",m=execute(source);
 assert.equal(m.response.stdout,"3\n");assert.equal(m.trace.complete,true);
 assert.ok(m.trace.events.some(e=>e.payload?.phase==="line-before"&&e.line===1));
 assert.ok(locals(m.trace).some(e=>e.line===2&&e.payload.name==="total"&&e.payload.value==="0"));
 assert.ok(locals(m.trace).some(e=>e.line===3&&e.payload.name==="total"&&e.payload.value==="3"));
 assert.ok(!m.trace.events.some(e=>e.kind==="variable-write"));
 assert.equal(m.trace.events.find(e=>e.kind==="output").line,undefined);
 assert.equal(m.trace.events.at(-1).kind,"complete");
 assert.ok(normalizeRuntimeTrace({trace:m.trace},source));
});
test("recursion and repeated calls retain distinct activation IDs for shadowed locals",()=>{
 const source="def f(x):\n    if x:\n        f(x - 1)\n    return x\nf(2)\nf(1)\n";
 const {trace}=execute(source),observations=locals(trace).filter(e=>e.payload.name==="x");
 assert.equal(trace.complete,true);
 assert.deepEqual(observations.map(e=>e.payload.value),["2","1","0","1","0"]);
 assert.equal(new Set(observations.map(e=>e.payload.frame)).size,5);
 assert.ok(observations.every(e=>e.payload.function==="f"));
 assert.equal(trace.events.filter(e=>e.kind==="call"&&e.payload.function==="f").length,5);
 assert.ok(trace.events.some(e=>e.payload?.phase==="return-or-yield"&&e.payload.function==="f"));
});
test("generator resumptions and handled exceptions are callbacks, not invented VM returns or failures",()=>{
 const {trace,response}=execute("def gen():\n    yield 1\n    yield 2\nfor x in gen():\n    print(x)\ntry:\n    1/0\nexcept ZeroDivisionError:\n    print('handled')\n");
 assert.equal(response.stdout,"1\n2\nhandled\n");assert.equal(response.exitCode,0);
 assert.ok(trace.events.filter(e=>e.payload?.function==="gen"&&e.kind==="call").length>=2);
 assert.ok(trace.events.some(e=>e.payload?.phase==="exception-event"&&e.kind==="operation"));
 assert.ok(!trace.events.some(e=>e.kind==="diagnostic"));
});
test("cyclic values and oversized locals do not trigger user repr or recursive inspection",()=>{
 const {trace,response}=execute("class Trap:\n    def __repr__(self):\n        raise RuntimeError('no repr')\na=Trap()\nb=[]\nb.append(b)\nlarge='x'*1000\nprint('done')\n");
 assert.equal(response.stdout,"done\n");assert.equal(response.exitCode,0);
 assert.equal(trace.truncated,true);assert.equal(trace.complete,false);
 assert.ok(locals(trace).some(e=>e.payload.name==="a"&&e.payload.value==="<object>"));
 assert.ok(locals(trace).some(e=>e.payload.name==="b"&&e.payload.value.includes("<object>")));
});
test("actual syntax/runtime failures and trace cap remain honest, including terminal-only fallback",()=>{
 const syntax=execute("if :\n");
 assert.equal(syntax.response.exitCode,1);assert.ok(syntax.trace.events.some(e=>e.kind==="diagnostic"&&e.line===undefined));
 const crash=execute("x=0\n1/x\n");
 assert.equal(crash.response.exitCode,1);assert.ok(crash.trace.events.some(e=>e.kind==="diagnostic"));
 const long=execute("for i in range(1000):\n    x=i\n");
 assert.equal(long.trace.events.length,256);assert.equal(long.trace.complete,false);assert.equal(long.trace.truncated,true);
 const clipped=projectPythonTrace({raw:"[]",stdout:"x".repeat(500)});
 assert.equal(clipped.complete,false);assert.equal(clipped.events[0].line,undefined);
 const malformed=projectPythonTrace({raw:"bad json",stderr:"error",exitCode:1});
 assert.equal(malformed.complete,false);assert.equal(malformed.events[0].kind,"diagnostic");
});
