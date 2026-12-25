"""Diagnosis-bound autonomous Python repair candidate generation (Ultimate 045).

Generates small AST mutations from authenticated diagnosis evidence. It never
reads trusted expected outputs, executes candidates, accepts a repair, or grants
release authority. Acceptance remains exclusively with AutonomousRepairLoop.
"""
from dataclasses import dataclass
import ast,hashlib,hmac,json,time
from bountyops_authority import canonical
from bountyops_check_catalog import digest
from bountyops_failure_diagnosis import DiagnosisBundle,TrustedFailureDiagnoser
from bountyops_repository import Repository,Candidate,FilePolicy
from bountyops_repo_verification_chain import TrustedRepositorySuite,RepositorySuiteBundle
from bountyops_workspace import CandidateWorkspace
from bountyops_repair_capability import structural_variants

@dataclass(frozen=True)
class GeneratedRepair:
 draft:bytes; sha256:str; mutation:str; module:str; symbol:str; release_authorized:bool=False

class _Mutator(ast.NodeTransformer):
 def __init__(self,target_symbol,target_index,replacement):
  self.target_symbol=target_symbol;self.target_index=target_index;self.replacement=replacement;self.inside=False;self.index=0;self.changed=False
 def visit_FunctionDef(self,node):
  old=self.inside;self.inside=self.inside or node.name==self.target_symbol
  node=self.generic_visit(node);self.inside=old;return node
 def visit_AsyncFunctionDef(self,node):return self.visit_FunctionDef(node)
 def generic_visit(self,node):
  if self.inside and self._eligible(node):
   i=self.index;self.index+=1
   if i==self.target_index:
    self.changed=True;return ast.copy_location(self.replacement(node),node)
  return super().generic_visit(node)
 @staticmethod
 def _eligible(n):
  return ((isinstance(n,ast.Constant) and type(n.value) is int and -1000<=n.value<=1000) or
          isinstance(n,ast.BinOp) or isinstance(n,ast.Compare))

def _variants(node):
 if isinstance(node,ast.Constant) and type(node.value) is int:
  for v,label in ((node.value-1,'int-1'),(node.value+1,'int+1'),(0,'int-0'),(1,'int-1const')):
   if v!=node.value: yield label,lambda n,v=v:ast.Constant(v)
 elif isinstance(node,ast.BinOp):
  ops=((ast.Add,'op-add'),(ast.Sub,'op-sub'),(ast.Mult,'op-mul'),(ast.FloorDiv,'op-floordiv'),(ast.Mod,'op-mod'))
  for cls,label in ops:
   if not isinstance(node.op,cls):yield label,lambda n,cls=cls:ast.BinOp(left=n.left,op=cls(),right=n.right)
 elif isinstance(node,ast.Compare) and len(node.ops)==1:
  current=type(node.ops[0]); near={ast.GtE:((ast.Gt,'cmp-gt'),),ast.Gt:((ast.GtE,'cmp-ge'),),ast.LtE:((ast.Lt,'cmp-lt'),),ast.Lt:((ast.LtE,'cmp-le'),)}
  ops=near.get(current,())+((ast.Eq,'cmp-eq'),(ast.NotEq,'cmp-ne'),(ast.Lt,'cmp-lt'),(ast.LtE,'cmp-le'),(ast.Gt,'cmp-gt'),(ast.GtE,'cmp-ge'))
  for cls,label in ops:
   if not isinstance(node.ops[0],cls):yield label,lambda n,cls=cls:ast.Compare(left=n.left,ops=[cls()],comparators=n.comparators)

def _fair_mutations(text,symbol):
 """Round-robin mutation families; preserve AST preorder indices."""
 nodes=[]
 class Visitor(ast.NodeVisitor):
  inside=False
  def visit_FunctionDef(self,n):
   old=self.inside;self.inside=old or n.name==symbol;self.generic_visit(n);self.inside=old
  visit_AsyncFunctionDef=visit_FunctionDef
  def generic_visit(self,n):
   if self.inside and _Mutator._eligible(n):nodes.append(n)
   super().generic_visit(n)
 Visitor().visit(ast.parse(text))
 # Boundary comparisons and literal perturbations precede broad operator search.
 def priority(pair):
  n=pair[1]
  return 0 if isinstance(n,ast.Compare) else 1 if isinstance(n,ast.Constant) else 2
 streams=[(i,iter(_variants(n))) for i,n in sorted(enumerate(nodes),key=priority)]
 while streams:
  remaining=[]
  for i,it in streams:
   item=next(it,None)
   if item is None:continue
   label,repl=item;t=ast.parse(text);m=_Mutator(symbol,i,repl);t=m.visit(t);ast.fix_missing_locations(t)
   if m.changed:yield label,t
   remaining.append((i,it))
  streams=remaining
 for sv in structural_variants(ast.parse(text),symbol):yield sv.label,sv.tree

def _round_robin(streams):
 streams=list(map(iter,streams))
 while streams:
  remaining=[]
  for it in streams:
   try:item=next(it)
   except StopIteration:continue
   yield item
   remaining.append(it)
  streams=remaining

class DiagnosisBoundRepairGenerator:
 def __init__(self,key,*,diagnoser,max_candidates=8,ordering="fair-v2"):
  if type(key) is not bytes or len(key)<32 or type(diagnoser) is not TrustedFailureDiagnoser or type(max_candidates) is not int or not 1<=max_candidates<=32:raise ValueError('Trusted repair generator inputs required')
  if ordering not in ("legacy-v1","fair-v2"):raise ValueError("Unknown repair ordering")
  self._key=key;self._diagnoser=diagnoser;self.max_candidates=max_candidates;self.ordering=ordering
  self.policy_sha256=digest(canonical({'schema':1,'version':'diagnosis-bound-generator-v1' if ordering=='legacy-v1' else 'diagnosis-bound-generator-v2','diagnosis_policy':diagnoser._policy,'language':'python','operators':['integer','binary','compare','structural','exception-guard'],'max_candidates':max_candidates,'expected_outputs_visible':False,'verification':False,'acceptance':False,'release_authority':False}))
 def generate(self,repository,workspace,source_candidate,suite,source_suite,diagnosis,*,now=None):
  stamp=int(time.time()) if now is None else now
  if type(repository) is not Repository or type(workspace) is not CandidateWorkspace or type(source_candidate) is not Candidate or type(suite) is not TrustedRepositorySuite or type(source_suite) is not RepositorySuiteBundle or type(diagnosis) is not DiagnosisBundle:raise ValueError('Trusted generation evidence required')
  dr=self._diagnoser.inspect(workspace,source_candidate,suite,source_suite,diagnosis,now=stamp)
  if dr is None or dr['status']!='DIAGNOSED':return ()
  module_paths={m.module:m.path for p in suite.plans for m in p.modules};base={f.path:f for f in repository.inspect(workspace.receipt.commit,FilePolicy(tuple(sorted(set(module_paths.values()))))).files}
  out=[];seen=set()
  hypotheses=dr['hypotheses']
  if self.ordering=="fair-v2":
   def stream(h):
    module,symbol=h['module'],h['symbol'];path=module_paths.get(module)
    if symbol=='<module>' or path is None or path not in base:return
    try:text=workspace.read_verified(path).decode('utf-8');ast.parse(text)
    except (ValueError,UnicodeError,SyntaxError):return
    for label,t in _fair_mutations(text,symbol):
     replacement=ast.unparse(t)+'\n'
     draft=canonical({'schema':1,'changes':[{'path':path,'before_sha256':base[path].sha256,'replacement':replacement}]})
     yield GeneratedRepair(draft,hashlib.sha256(draft).hexdigest(),label,module,symbol,False)
   for item in _round_robin(stream(h) for h in hypotheses):
    if item.sha256 in seen:continue
    seen.add(item.sha256);out.append(item)
    if len(out)>=self.max_candidates:break
   return tuple(out)
  per_hypothesis=max(1,self.max_candidates//max(1,len(hypotheses)))
  for h in hypotheses:
   hstart=len(out);module,symbol=h['module'],h['symbol'];path=module_paths.get(module)
   if symbol=='<module>' or path is None or path not in base:continue
   try:text=workspace.read_verified(path).decode('utf-8');tree=ast.parse(text)
   except (ValueError,UnicodeError,SyntaxError):continue
   # Enumerate eligible nodes inside the diagnosed symbol, then one mutation per candidate.
   probe=_Mutator(symbol,10**9,lambda n:n);probe.visit(ast.parse(text));count=probe.index
   for idx in range(count):
    if len(out)-hstart>=per_hypothesis:break
    finder=_Mutator(symbol,idx,lambda n:n);finder.visit(ast.parse(text))
    # locate original eligible node deterministically
    nodes=[]
    class V(ast.NodeVisitor):
     inside=False
     def visit_FunctionDef(self,n):
      old=self.inside;self.inside=self.inside or n.name==symbol;self.generic_visit(n);self.inside=old
     visit_AsyncFunctionDef=visit_FunctionDef
     def generic_visit(self,n):
      if self.inside and _Mutator._eligible(n):nodes.append(n)
      super().generic_visit(n)
    V().visit(ast.parse(text))
    if idx>=len(nodes):continue
    for label,repl in _variants(nodes[idx]):
     t=ast.parse(text);m=_Mutator(symbol,idx,repl);t=m.visit(t);ast.fix_missing_locations(t)
     if not m.changed:continue
     replacement=ast.unparse(t)+'\n';draft=canonical({'schema':1,'changes':[{'path':path,'before_sha256':base[path].sha256,'replacement':replacement}]});d=hashlib.sha256(draft).hexdigest()
     if d in seen:continue
     seen.add(d);out.append(GeneratedRepair(draft,d,label,module,symbol,False))
     if len(out)>=self.max_candidates:return tuple(out)
     if len(out)-hstart>=per_hypothesis:break
   if len(out)-hstart>=per_hypothesis:continue
   # Structural and exception-contract candidates are generic source-driven
   # templates. They are intentionally generated after smaller expression edits.
   for sv in structural_variants(ast.parse(text),symbol):
    replacement=ast.unparse(sv.tree)+'\n';draft=canonical({'schema':1,'changes':[{'path':path,'before_sha256':base[path].sha256,'replacement':replacement}]});d=hashlib.sha256(draft).hexdigest()
    if d in seen:continue
    seen.add(d);out.append(GeneratedRepair(draft,d,sv.label,module,symbol,False))
    if len(out)>=self.max_candidates:return tuple(out)
    if len(out)-hstart>=per_hypothesis:break
  return tuple(out)
