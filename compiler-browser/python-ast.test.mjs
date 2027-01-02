import assert from "node:assert/strict";
import test from "node:test";
import {spawnSync} from "node:child_process";
import {PYTHON_AST_SOURCE,projectPythonAst,MAX_PYTHON_AST_NODES} from "./host/bountyforge/python-ast.mjs";
function parse(source){
 const script="import sys\n__bf_ast_source = sys.stdin.read()\n"+PYTHON_AST_SOURCE.replace("__bf_parse_ast(__bf_ast_source)\n","print(__bf_parse_ast(__bf_ast_source))\n");
 const run=spawnSync("python3",["-c",script],{input:source,encoding:"utf8",timeout:5000});
 assert.equal(run.status,0,run.stderr);
 return projectPythonAst(run.stdout,source);
}
test("actual CPython AST spans map UTF-8 byte offsets to exact UTF-16 columns",()=>{
 const source='def f():\r\n    return "🙂" + "值"\r\nprint(f())';
 const a=parse(source);
 assert.equal(a.evidence,"parsed-ast");assert.equal(a.parser,"CPython ast");assert.equal(a.truncated,false);
 const constants=a.nodes.filter(n=>n.kind==="Constant");
 assert.deepEqual(constants[0].span,{startLine:2,startColumn:12,endLine:2,endColumn:16});
 assert.deepEqual(constants[1].span,{startLine:2,startColumn:19,endLine:2,endColumn:22});
 assert.ok(a.nodes.some(n=>n.kind==="Add"&&!n.span));
 const f=a.nodes.find(n=>n.kind==="FunctionDef");assert.equal(f.parent,0);assert.equal(f.field,"body[0]");
 assert.deepEqual(f.span,{startLine:1,startColumn:1,endLine:2,endColumn:22});
});
test("AST does not execute user code, parse errors do not invent structure, bounded prefix is marked",()=>{
 assert.ok(parse('raise RuntimeError("do not execute")').nodes.some(n=>n.kind==="Raise"));
 assert.equal(parse("def broken("),undefined);
 const a=parse(Array.from({length:300},(_,i)=>"x="+i).join("\n"));
 assert.equal(a.nodes.length,MAX_PYTHON_AST_NODES);assert.equal(a.truncated,true);
 assert.ok(a.nodes.every((n,i)=>i===n.id&&(n.parent===null||n.parent<i)));
});
test("invalid producer spans and parent IDs cannot fabricate parser output",()=>{
 const root={id:0,parent:null,field:"root",kind:"Module"};
 const child={id:1,parent:0,field:"body[0]",kind:"Expr",span:[1,0,1,1]};
 assert.equal(projectPythonAst(JSON.stringify({truncated:false,nodes:[root,child]}),"🙂"),undefined,"byte offset splits Unicode");
 assert.equal(projectPythonAst(JSON.stringify({truncated:false,nodes:[root,{...child,parent:1}]}),"x"),undefined);
});
