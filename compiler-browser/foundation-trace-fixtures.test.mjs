// Operator/test-only regression. The source bank and answer keys are never
// imported by the browser package or bundled into the runtime.
import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import {PYTHON_TRACE_SETUP,projectPythonTrace} from "./host/bountyforge/python-trace.mjs";
import {PYTHON_AST_SOURCE,projectPythonAst} from "./host/bountyforge/python-ast.mjs";
import {normalizeRuntimeTrace} from "../frontend/src/utils/runtimeEvidence.mjs";

// Independent, bounded AST arithmetic oracle for the exact nominated
// assignment/output fixtures. All other source is rejected before execution.
// This test uses native CPython callbacks, not a simulated Pyodide claim.
const wrapper=`
import ast, contextlib, io, json, sys
source = sys.stdin.read()
tree = ast.parse(source, filename='<student>', mode='exec')
state = {}
before = {}
stdout = ''
def evaluate(node):
    if type(node) is ast.Constant and type(node.value) is int and abs(node.value) <= 1000:
        return node.value
    if type(node) is ast.Name and node.id in state:
        return state[node.id]
    if type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult):
        left, right = evaluate(node.left), evaluate(node.right)
        result = left + right if type(node.op) is ast.Add else left - right if type(node.op) is ast.Sub else left * right
        assert abs(result) <= 1000000
        return result
    raise ValueError('unsupported foundation expression')
assert 1 <= len(tree.body) <= 16
for index, statement in enumerate(tree.body):
    assert statement.lineno == index + 1 and statement.end_lineno == statement.lineno
    before[str(statement.lineno)] = {key:str(value) for key,value in state.items()}
    if type(statement) is ast.Assign and len(statement.targets) == 1 and type(statement.targets[0]) is ast.Name:
        assert index < len(tree.body)-1
        target = statement.targets[0].id
        assert target.isascii() and target.isidentifier() and not target.startswith('_') and target != 'print'
        state[target] = evaluate(statement.value)
    elif type(statement) is ast.Expr and type(statement.value) is ast.Call:
        call = statement.value
        assert index == len(tree.body)-1 and type(call.func) is ast.Name and call.func.id == 'print' and not call.keywords and 1 <= len(call.args) <= 8
        stdout = ' '.join(str(evaluate(arg)) for arg in call.args) + '\\n'
    else:
        raise ValueError('unsupported foundation statement')
assert stdout
__bf_ast_source = source
${PYTHON_AST_SOURCE.replace("__bf_parse_ast(__bf_ast_source)\n", "parsed_evidence = __bf_parse_ast(__bf_ast_source)\n")}
out, err = io.StringIO(), io.StringIO()
${PYTHON_TRACE_SETUP}
try:
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        exec(compile(source, '<student>', 'exec'), {'__name__':'__main__','__builtins__':{'print':print}})
finally:
    sys.settrace(None)
print(json.dumps({'raw':json.dumps(__bf_trace_events,allow_nan=False),'traceTruncated':__bf_trace_truncated,
 'stdout':out.getvalue(),'stderr':err.getvalue(),'exitCode':0,'parsedEvidence':parsed_evidence,'oracle':{'before':before,'stdout':stdout}},allow_nan=False))
`;

function execute(source){
 const run=spawnSync("python3",["-I","-S","-c",wrapper],{input:source,encoding:"utf8",timeout:5000});
 assert.equal(run.status,0,"Source-bound native execution/oracle failed");
 return JSON.parse(run.stdout);
}
function observedStates(trace){
 const current={},states={};
 let activeLine=null;
 const finish=()=>{if(activeLine!==null)states[String(activeLine)]={...current};};
 for(const event of trace.events){
  const payload=event.payload;
  if(payload?.phase==="call-or-resume"||payload?.phase==="return-or-yield"||payload?.phase==="line-before"){
   finish();activeLine=payload.phase==="line-before"?event.line:null;
  }
  if(payload?.phase==="local-observation")current[payload.name]=payload.value;
  if(payload?.phase==="local-removed")delete current[payload.name];
 }
 finish();
 return states;
}
test("all twelve exact variable candidates match independent state oracle, actual parser spans and real callback trace",()=>{
 const file=readFileSync(new URL("../backend/app/data/releases/foundation_review_candidates.json",import.meta.url));
 assert.equal(createHash("sha256").update(file).digest("hex"),"2cece79dab2bff7f83637c67aeffe7589454c02e0bf93a535ac32b27950cebfc","Changed candidate bank needs a fresh source-bound verification");
 const {questions}=JSON.parse(file.toString("utf8"));
 assert.equal(questions.length,12);assert.equal(questions.filter(q=>q.assessment_only===true).length,10);
 assert.equal(new Set(questions.map(q=>q.family)).size,12);
 for(const q of questions){
  assert.equal(q.skill_id,"coding.variables");assert.equal(q.review_state,"unverified");
  const prefix="What does this Python 3 program print?\n\n";
  assert.ok(q.question.startsWith(prefix));
  const source=q.question.slice(prefix.length);
  const run=execute(source),actual=projectPythonTrace(run);
  assert.equal(run.stdout,run.oracle.stdout,q.id);
  assert.equal(run.stderr,"",q.id);
  assert.equal(run.stdout.trimEnd(),q.options[q.correct_index],q.id);
  assert.equal(actual.complete,true,q.id);assert.equal(actual.truncated,false,q.id);
  assert.deepEqual(observedStates(actual),run.oracle.before,q.id);
  assert.ok(!actual.events.some(event=>event.kind==="variable-write"),q.id);
  assert.equal(actual.events.find(event=>event.kind==="output").line,undefined,q.id);
  const syntax=projectPythonAst(run.parsedEvidence,source);
  assert.ok(syntax&&!syntax.truncated,q.id);
  assert.equal(syntax.evidence,"parsed-ast",q.id);
  const top=syntax.nodes.filter(node=>node.parent===0);
  const lines=source.split(/\r\n|\r|\n/).filter(line=>line.trim());
  assert.equal(top.length,lines.length,q.id);
  top.forEach((node,i)=>{
    assert.equal(node.kind,i===top.length-1?"Expr":"Assign",q.id);
    assert.equal(node.field,"body["+i+"]",q.id);
    assert.deepEqual(node.span,{startLine:i+1,startColumn:1,endLine:i+1,endColumn:lines[i].length+1},q.id);
  });
  // Source overlap only; callback observations do not prove a particular AST
  // node executed. The test evaluates actual preview boundary behavior without
  // changing any canonical answers or exposing the private candidate bank.
  const normalized=normalizeRuntimeTrace({trace:{...actual,parsedSyntax:syntax}},source);
  assert.deepEqual(normalized.parsedSyntax,syntax,q.id);
  assert.deepEqual(normalized.events,actual.events,q.id);
 }
});
test("test oracle fails closed on non-foundation AST before guest execution",()=>{
 for(const source of ["import os\nprint(1)","x = 1\nprint(open('no'))","x = 5 / 2\nprint(x)","while True:\n    pass","x=1; print(x)"]){
  const run=spawnSync("python3",["-I","-S","-c",wrapper],{input:source,encoding:"utf8",timeout:5000});
  assert.notEqual(run.status,0);
  assert.equal(run.stdout,"");
 }
});
