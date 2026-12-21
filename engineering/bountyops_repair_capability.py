"""Generic bounded Python repair mutations (Ultimate 047).

Candidate generation is source-structure driven only.  This module has no test
oracle, expected-output, verification, acceptance, deployment, or release API.
"""
from dataclasses import dataclass
import ast

@dataclass(frozen=True)
class CapabilityMutation:
 label:str
 tree:ast.AST

class _FunctionLocator(ast.NodeVisitor):
 def __init__(self,symbol):self.symbol=symbol;self.node=None
 def visit_FunctionDef(self,node):
  if self.node is None and node.name==self.symbol:self.node=node;return
  self.generic_visit(node)
 visit_AsyncFunctionDef=visit_FunctionDef

def _clone(tree):return ast.parse(ast.unparse(tree))

def structural_variants(tree,symbol):
 """Return deterministic generic structural candidates for one function."""
 loc=_FunctionLocator(symbol);loc.visit(tree);fn=loc.node
 if fn is None:return ()
 out=[]
 # Negation/removal of negation on return values is useful for predicate defects.
 for i,stmt in enumerate(fn.body):
  if isinstance(stmt,ast.Return) and stmt.value is not None:
   t=_clone(tree);f=_FunctionLocator(symbol);f.visit(t);r=f.node.body[i]
   if isinstance(r.value,ast.UnaryOp) and isinstance(r.value.op,ast.Not):r.value=r.value.operand;label='return-unnot'
   else:r.value=ast.UnaryOp(op=ast.Not(),operand=r.value);label='return-not'
   ast.fix_missing_locations(t);out.append(CapabilityMutation(label,t))
   # Generic sequence transforms.  The verifier, not the generator, selects.
   for call,label in (('sorted','return-sorted'),('reversed','return-reversed')):
    t=_clone(tree);f=_FunctionLocator(symbol);f.visit(t);r=f.node.body[i]
    r.value=ast.Call(func=ast.Name(id=call,ctx=ast.Load()),args=[r.value],keywords=[])
    if call=='reversed':r.value=ast.Call(func=ast.Name(id='list',ctx=ast.Load()),args=[r.value],keywords=[])
    ast.fix_missing_locations(t);out.append(CapabilityMutation(label,t))
 # Bounded exception-contract templates for positional arguments. No expected
 # exception type is read; common safe templates are independently verified.
 args=[a.arg for a in fn.args.args]
 for arg in args[:3]:
  for exc,label in (('ValueError','guard-none-valueerror'),('TypeError','guard-none-typeerror')):
   t=_clone(tree);f=_FunctionLocator(symbol);f.visit(t)
   guard=ast.If(test=ast.Compare(left=ast.Name(id=arg,ctx=ast.Load()),ops=[ast.Is()],comparators=[ast.Constant(None)]),body=[ast.Raise(exc=ast.Call(func=ast.Name(id=exc,ctx=ast.Load()),args=[],keywords=[]),cause=None)],orelse=[])
   f.node.body.insert(0,guard);ast.fix_missing_locations(t);out.append(CapabilityMutation(label,t))
 return tuple(out)
