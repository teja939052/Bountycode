"""Deterministic read-only repository intelligence for trusted Python source."""
from dataclasses import dataclass,asdict
import ast,hashlib,json
from bountyops_authority import canonical
from bountyops_repository import Repository,FilePolicy,Snapshot
SCHEMA=1; VERSION="repository-intelligence-v1"
def _sha(x): return hashlib.sha256(canonical(x)).hexdigest()
@dataclass(frozen=True)
class Symbol:
 path:str; module:str; name:str; kind:str; lineno:int; end_lineno:int; calls:tuple; references:tuple
@dataclass(frozen=True)
class RepositoryIntelligence:
 report:bytes
 sha256:str
 release_authorized:bool=False
class RepositoryIntelligenceEngine:
 def __init__(self,*,max_depth=3,max_context_symbols=24):
  if type(max_depth) is not int or not 1<=max_depth<=6 or type(max_context_symbols) is not int or not 1<=max_context_symbols<=128: raise ValueError("Invalid intelligence bounds")
  self.max_depth=max_depth; self.max_context_symbols=max_context_symbols
  self.policy_sha256=_sha({"schema":SCHEMA,"version":VERSION,"max_depth":max_depth,"max_context_symbols":max_context_symbols,"read_only":True,"release_authority":False})
 def analyze(self,repository,commit,policy):
  if type(repository) is not Repository or type(policy) is not FilePolicy: raise ValueError("Trusted repository and policy required")
  snap=repository.inspect(commit,policy); modules={self._module(f.path):f.path for f in snap.files if f.path.endswith(".py")}
  symbols=[]; edges=set()
  for f in snap.files:
   if not f.path.endswith(".py"): continue
   try: tree=ast.parse(f.content.decode("utf-8"),filename=f.path)
   except SyntaxError: raise ValueError("Trusted source is not parseable")
   mod=self._module(f.path); aliases=self._imports(tree,modules)
   defs={n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
   for name,n in sorted(defs.items()):
    calls=set(); refs=set()
    for x in ast.walk(n):
     if isinstance(x,ast.Call):
      if isinstance(x.func,ast.Name):
       calls.add(x.func.id)
       if x.func.id in defs: edges.add((f"{mod}:{name}",f"{mod}:{x.func.id}","call"))
      elif isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Name):
       a=x.func.value.id
       if a in aliases: edges.add((f"{mod}:{name}",f"{aliases[a]}:{x.func.attr}","call"))
     if isinstance(x,ast.Name): refs.add(x.id)
    symbols.append(Symbol(f.path,mod,name,type(n).__name__,n.lineno,getattr(n,"end_lineno",n.lineno),tuple(sorted(calls)),tuple(sorted(refs))))
   for alias,target in sorted(aliases.items()): edges.add((f"{mod}:<module>",f"{target}:<module>","import"))
  payload={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"commit":snap.commit,"file_policy_sha256":policy.sha256,"snapshot_sha256":snap.sha256,
   "symbols":[asdict(s) for s in sorted(symbols,key=lambda x:(x.path,x.lineno,x.name))],
   "edges":[{"source":a,"target":b,"kind":k} for a,b,k in sorted(edges)],"release_authorized":False}
  report=canonical(payload); return RepositoryIntelligence(report,hashlib.sha256(report).hexdigest(),False)
 def inspect(self,intel,*,commit,policy):
  try:
   if type(intel) is not RepositoryIntelligence or intel.release_authorized or hashlib.sha256(intel.report).hexdigest()!=intel.sha256:return None
   r=json.loads(intel.report.decode("ascii"))
   if r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self.policy_sha256 or r["commit"]!=commit or r["file_policy_sha256"]!=policy.sha256 or r["release_authorized"] is not False:return None
   return r
  except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError): return None
 def impact(self,intel,*,commit,policy,seeds):
  r=self.inspect(intel,commit=commit,policy=policy)
  if r is None or type(seeds) is not tuple or not seeds or any(type(x) is not str for x in seeds): raise ValueError("Trusted intelligence and seeds required")
  known={f"{s['module']}:{s['name']}" for s in r["symbols"]}|{e["source"] for e in r["edges"]}|{e["target"] for e in r["edges"]}
  if any(x not in known for x in seeds): raise ValueError("Unknown impact seed")
  # Include both dependencies and dependents: a changed callee impacts callers.
  adj={}
  for e in r["edges"]:
   adj.setdefault(e["source"],set()).add(e["target"]); adj.setdefault(e["target"],set()).add(e["source"])
  dist={x:0 for x in seeds}; q=list(sorted(seeds))
  while q:
   cur=q.pop(0)
   if dist[cur]>=self.max_depth: continue
   for nxt in sorted(adj.get(cur,())):
    if nxt not in dist: dist[nxt]=dist[cur]+1; q.append(nxt)
  ordered=sorted(dist,key=lambda x:(dist[x],x))[:self.max_context_symbols]
  symmap={f"{s['module']}:{s['name']}":s for s in r["symbols"]}
  context=[{"symbol":x,"distance":dist[x],"path":symmap[x]["path"] if x in symmap else None,"lineno":symmap[x]["lineno"] if x in symmap else None} for x in ordered]
  return {"schema":1,"intelligence_sha256":intel.sha256,"seeds":list(seeds),"context":context,"truncated":len(dist)>len(ordered),"release_authorized":False}
 @staticmethod
 def _module(path):
  x=path[:-3] if path.endswith(".py") else path
  if x.endswith("/__init__"): x=x[:-9]
  return x.replace("/",".")
 @staticmethod
 def _imports(tree,modules):
  out={}
  for n in tree.body:
   if isinstance(n,ast.Import):
    for a in n.names:
     if a.name in modules: out[a.asname or a.name.split(".")[0]]=a.name
   elif isinstance(n,ast.ImportFrom) and n.module in modules:
    out[n.module.split(".")[-1]]=n.module
  return out
