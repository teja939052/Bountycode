"""Private DSA workbook teaching traces, modeled from a small AST subset.

Never exec/eval source or publish workbook fixtures. Existing expected results
are regression oracles, not independent grading, native parity or approval.
"""
import argparse
import ast
import gzip
import json
import math
import operator
from copy import deepcopy
from pathlib import Path

from app.services.practice_walkthrough import validate_walkthrough
from app.services.question_release import digest
from scripts.build_pseudocode_teaching_traces import ROOT, Unsupported, ReturnValue, BreakLoop, ContinueLoop
from scripts.parametric_review_handoff import source_blob
from scripts.question_visual_rollout import records

SOURCE = "app/data/intake/questions _json_files/BountyCode_DSA_500_Complete_Code_Draft.json"
BIN = {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.FloorDiv:operator.floordiv,
       ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow,ast.BitAnd:operator.and_,ast.BitOr:operator.or_,
       ast.BitXor:operator.xor,ast.LShift:operator.lshift,ast.RShift:operator.rshift}
CMP = {ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,
       ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Is:operator.is_,ast.IsNot:operator.is_not,ast.In:lambda a,b:a in b,ast.NotIn:lambda a,b:a not in b}


def bounded(value, depth=0):
    if value is None or type(value) is bool:
        return value
    if type(value) is int and value.bit_length() <= 128:
        return value
    if type(value) is float and math.isfinite(value):
        return value
    if type(value) is str and len(value)<=256:
        return value
    if type(value) in (list,tuple) and depth<2 and len(value)<=512:
        for v in value:bounded(v,depth+1)
        return value
    raise Unsupported("value bound")


def display(value):
    raw=repr(value)
    if len(raw)<=180:return raw
    return raw[:135]+f" … (display shortened; {len(value)} items)" if type(value) in (list,tuple) else raw[:150]+" … (display shortened)"


def binary(op,a,b):
    if isinstance(op,ast.Mult):
        seq,k=(a,b) if type(a) in (list,tuple,str) else (b,a)
        if type(seq) in (list,tuple,str) and type(k) is int:
            if len(seq)*max(0,k)>512 or any(type(v) in (list,tuple) for v in seq):
                raise Unsupported("sequence multiplication")
            return bounded(seq*k)
    fn=BIN.get(type(op))
    if fn is None or type(a) not in (int,float,bool) or type(b) not in (int,float,bool):
        raise Unsupported("binary operands")
    if isinstance(op,ast.Pow) and (type(b) is not int or not 0<=b<=16):
        raise Unsupported("power bound")
    if isinstance(op,(ast.LShift,ast.RShift)) and not 0<=b<=128:
        raise Unsupported("shift bound")
    return bounded(fn(a,b))


class WorkbookModel:
    def __init__(self):
        self.env={}
        self.functions={}
        self.depth=0
        self.frames=[]
        self.budget=25000
        self.previous={}

    def tick(self):
        self.budget-=1
        if self.budget<0:raise Unsupported("step budget")

    def snapshot(self,node,caption,result=None,returning=False):
        if len(self.frames)>=5000:raise Unsupported("frame budget")
        # Changed values have priority; bounded snapshots are intentionally
        # selective and never imply omitted variables were deleted.
        values={k:display(v) for k,v in self.env.items()}
        ranked=sorted(values,key=lambda k:(self.previous.get((self.depth,k))==values[k],k))
        cells=[{"label":k,"value":values[k]} for k in ranked[:10]]
        cells.append({"label":"Modeled call depth","value":str(self.depth)})
        if returning:cells.append({"label":"Return value","value":display(result)})
        if len(ranked)>10:caption+=" (showing up to ten bindings, changed values first)"
        self.previous={(self.depth,k):v for k,v in values.items()}
        self.frames.append({"layout":"relation","caption":caption,"cells":cells,"source_line":node.lineno})

    def expr(self,node):
        self.tick()
        if isinstance(node,ast.Constant):return bounded(node.value)
        if isinstance(node,ast.Name) and node.id in self.env:return self.env[node.id]
        if isinstance(node,(ast.List,ast.Tuple)):
            seq=[self.expr(x) for x in node.elts]
            return bounded(seq if isinstance(node,ast.List) else tuple(seq))
        if isinstance(node,ast.BinOp):return binary(node.op,self.expr(node.left),self.expr(node.right))
        if isinstance(node,ast.UnaryOp):
            v=self.expr(node.operand)
            if isinstance(node.op,ast.Not):return not v
            if isinstance(node.op,ast.USub) and type(v) in (int,float):return bounded(-v)
        if isinstance(node,ast.BoolOp):
            v=self.expr(node.values[0])
            for nxt in node.values[1:]:
                if (isinstance(node.op,ast.And) and not v) or (isinstance(node.op,ast.Or) and v):return v
                v=self.expr(nxt)
            return v
        if isinstance(node,ast.IfExp):return self.expr(node.body if self.expr(node.test) else node.orelse)
        if isinstance(node,ast.Compare):
            a=self.expr(node.left)
            for op,nxt in zip(node.ops,node.comparators):
                b=self.expr(nxt);fn=CMP.get(type(op))
                if fn is None:raise Unsupported("comparison")
                if not fn(a,b):return False
                a=b
            return True
        if isinstance(node,ast.Subscript):return bounded(self.expr(node.value)[self.index(node.slice)])
        if isinstance(node,ast.GeneratorExp):
            return list(self.generate(node))
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="append" and not node.keywords and len(node.args)==1:
            a=self.expr(node.func.value);v=self.expr(node.args[0])
            if type(a) is not list or len(a)>=512 or type(v) in (list,tuple):raise Unsupported("append bound")
            a.append(v);return None
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            if node.func.id=="next" and len(node.args)==2 and isinstance(node.args[0],ast.GeneratorExp) and not node.keywords:
                default=self.expr(node.args[1])
                gen=self.generate(node.args[0])
                try:return next(gen,default)
                finally:gen.close()
            if node.func.id in ("min","max") and len(node.args)==1 and len(node.keywords)==1 and node.keywords[0].arg=="default":
                fn=min if node.func.id=="min" else max
                return bounded(fn(self.expr(node.args[0]),default=self.expr(node.keywords[0].value)))
            if node.func.id=="sorted" and len(node.args)==1 and {k.arg for k in node.keywords}=={"key","reverse"} and len(node.keywords)==2:
                kw={k.arg:k.value for k in node.keywords};key=kw["key"]
                if not isinstance(key,ast.Lambda) or len(key.args.args)!=1 or key.args.defaults or key.args.posonlyargs or key.args.kwonlyargs or key.args.vararg or key.args.kwarg or any(isinstance(n,ast.Call) for n in ast.walk(key.body)):
                    raise Unsupported("sort key shape")
                values=self.expr(node.args[0]);reverse=self.expr(kw["reverse"])
                if type(values) not in (list,tuple) or type(reverse) is not bool:raise Unsupported("sort operands")
                def key_value(v):
                    saved=self.env;self.env={**saved,key.args.args[0].arg:v}
                    try:return self.expr(key.body)
                    finally:self.env=saved
                return bounded(sorted(values,key=key_value,reverse=reverse))
            if node.keywords:raise Unsupported("keyword call")
            args=[self.expr(x) for x in node.args]
            name=node.func.id
            if name in self.functions:return self.call(self.functions[name],args)
            if name=="range" and 1<=len(args)<=3 and all(type(x) is int for x in args):
                r=range(*args)
                if len(r)>512:raise Unsupported("range bound")
                return list(r)
            if name=="enumerate" and len(args)==1 and type(args[0]) in (list,tuple):
                return bounded(list(enumerate(args[0])))
            if name=="zip" and args and all(type(x) in (list,tuple) for x in args):
                return bounded(list(zip(*args)))
            if name=="list" and len(args)==1 and type(args[0]) in (list,tuple,str):
                return bounded(list(args[0]))
            builtins={"any":any,"abs":abs,"int":int,"float":float,"bool":bool,"len":len,"min":min,"max":max,"sum":sum,"sorted":sorted,"ord":ord,"str":str}
            if name in builtins:return bounded(builtins[name](*args))
        raise Unsupported("expression "+type(node).__name__)

    def generate(self,node):
        if len(node.generators)!=1 or node.generators[0].is_async:
            raise Unsupported("comprehension shape")
        g=node.generators[0]
        # This subset allows only pure abs/bool/range inside the predicate or value; materialized
        # aggregates cannot introduce side effects or reorder modeled calls.
        if any(isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in ("abs","bool","range") or n.func.id in self.functions) for x in [node.elt,*g.ifs] for n in ast.walk(x)):
            raise Unsupported("comprehension call")
        values=self.expr(g.iter)
        if type(values) not in (list,tuple,str):raise Unsupported("comprehension input")
        old=self.env
        self.env=old.copy()
        try:
            for x in values:
                self.tick();self.bind(g.target,x)
                if all(self.expr(cond) for cond in g.ifs):yield self.expr(node.elt)
        finally:self.env=old

    def index(self,node):
        if isinstance(node,ast.Slice):
            return slice(*(self.expr(x) if x is not None else None for x in (node.lower,node.upper,node.step)))
        return self.expr(node)

    def bind(self,target,value):
        bounded(value)
        if isinstance(target,ast.Name) and not target.id.startswith("__") and len(target.id)<=64:
            self.env[target.id]=value
            if len(self.env)>64:raise Unsupported("local binding bound")
        elif isinstance(target,ast.Tuple) and type(value) in (list,tuple) and len(target.elts)==len(value):
            for t,v in zip(target.elts,value):self.bind(t,v)
        elif isinstance(target,ast.Subscript):
            a=self.expr(target.value);i=self.index(target.slice)
            if type(a) is not list:raise Unsupported("mutable target")
            if isinstance(i,slice):
                if type(value) not in (list,tuple) or any(type(v) in (list,tuple) for v in value) or len(a)+len(value)>1024:
                    raise Unsupported("slice assignment")
            elif type(value) in (list,tuple):raise Unsupported("nested mutation")
            a[i]=value
            bounded(a)
        else:raise Unsupported("assignment target")

    def define(self,node):
        a=node.args
        if node.decorator_list or a.posonlyargs or a.kwonlyargs or a.defaults or a.vararg or a.kwarg or len(a.args)>32:
            raise Unsupported("function signature")
        self.functions[node.name]=node

    def call(self,node,args):
        if self.depth>=24 or len(args)!=len(node.args.args):raise Unsupported("call boundary")
        old,old_functions,old_previous=self.env,self.functions,self.previous
        self.env=dict(zip((x.arg for x in node.args.args),args))
        self.functions=self.functions.copy()
        self.previous={}
        self.depth+=1
        try:
            self.snapshot(node,"Enter "+node.name)
            self.block(node.body)
            self.snapshot(node.body[-1],"Function finished without explicit return",None,True)
            return None
        except ReturnValue as done:return done.value
        finally:
            self.depth-=1
            self.env,self.functions,self.previous=old,old_functions,old_previous

    def block(self,nodes):
        for node in nodes:
            self.tick()
            if isinstance(node,ast.FunctionDef):self.define(node)
            elif isinstance(node,ast.Assign):
                value=self.expr(node.value)
                for target in node.targets:self.bind(target,value)
                self.snapshot(node,"After assignment")
            elif isinstance(node,ast.AugAssign):
                self.bind(node.target,binary(node.op,self.expr(node.target),self.expr(node.value)));self.snapshot(node,"After updating value")
            elif isinstance(node,ast.Return):
                value=self.expr(node.value) if node.value else None
                self.snapshot(node,"Return from current function",value,True);raise ReturnValue(value)
            elif isinstance(node,ast.If):
                condition=bool(self.expr(node.test));self.snapshot(node,"Condition: "+str(condition).lower())
                self.block(node.body if condition else node.orelse)
            elif isinstance(node,(ast.For,ast.While)) and not node.orelse:
                values=iter(self.expr(node.iter)) if isinstance(node,ast.For) else None
                while True:
                    self.tick()
                    if values is not None:
                        try:value=next(values)
                        except StopIteration:break
                        self.bind(node.target,value);self.snapshot(node,"Next loop value")
                    else:
                        condition=bool(self.expr(node.test));self.snapshot(node,"Loop condition: "+str(condition).lower())
                        if not condition:break
                    try:self.block(node.body)
                    except BreakLoop:break
                    except ContinueLoop:continue
            elif isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
                self.expr(node.value);self.snapshot(node,"After modeled call")
            elif isinstance(node,ast.Break):self.snapshot(node,"Exit loop");raise BreakLoop()
            elif isinstance(node,ast.Continue):self.snapshot(node,"Continue to next iteration");raise ContinueLoop()
            else:raise Unsupported("statement "+type(node).__name__)


def result_value(returned,args,encoding):
    if encoding=="ret":return returned
    if not isinstance(encoding,list) or len(encoding)!=2 or type(encoding[1]) is not int:
        raise Unsupported("result encoding")
    kind,index=encoding
    if not 0<=index<len(args) or type(args[index]) is not list:raise Unsupported("result index")
    a=args[index]
    if kind=="array":return a
    if kind=="prefix" and type(returned) is int and 0<=returned<=len(a):return a[:returned]
    if kind=="retarray":return [returned,*a]
    raise Unsupported("result encoding")


def same(actual,expected):
    if type(actual) in (int,float) and type(expected) in (int,float):
        return math.isclose(actual,expected,rel_tol=0,abs_tol=1e-9) if float in (type(actual),type(expected)) else actual==expected
    if type(actual) is list and type(expected) is list:
        return len(actual)==len(expected) and all(same(a,b) for a,b in zip(actual,expected))
    return type(actual) is type(expected) and actual==expected


def draft(q, case_index=0):
    impl=q["reference_implementations"]["python"]
    if impl.get("kind")!="callable_function" or not q.get("workbook_function_tests"):raise Unsupported("no callable fixture")
    code=impl["source"]
    if len(code)>20000 or code.count("\n")>=500:raise Unsupported("source bound")
    tree=ast.parse(code)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef) or sum(1 for _ in ast.walk(tree))>3000:
        raise Unsupported("module shape")
    case=q["workbook_function_tests"][case_index]
    args=bounded(deepcopy(case["arguments"]))
    model=WorkbookModel()
    model.define(tree.body[0])
    returned=model.call(tree.body[0],args)
    actual=result_value(returned,args,case["result_encoding"])
    if not same(actual,case["expected"]):raise Unsupported("workbook expected result disagreement")
    model.frames.append({"caption":"Modeled workbook fixture result · interpretation, not native execution",
     "source_line":model.frames[-1]["source_line"],"layout":"relation","cells":[{"label":"Fixture result","value":display(actual)}]})
    n=len(model.frames)
    picks=range(n) if n<=80 else [i*(n-1)//79 for i in range(80)]
    frames=[];prev=-1
    for i in picks:
        f=dict(model.frames[i])
        if i-prev>1:f["caption"]=f"Sampled event {i+1}; {i-prev-1} intermediate events omitted. "+f["caption"]
        frames.append(f);prev=i
    # The workbook's result is not the canonical free-text solution key.
    answer=json.dumps(actual,ensure_ascii=False,separators=(",",":"))
    walk={"version":"practice-walkthrough-v1","review_status":"UNVERIFIED","title":"Model "+q["topic"],
          "answer":answer,"frames":frames,"complexity":None,"source":{"language":"python","code":code}}
    if validate_walkthrough(walk,answer,expected_status="UNVERIFIED") is None:raise Unsupported("walkthrough bounds")
    return walk,n


def build(root=ROOT):
    raw=(root/SOURCE).read_bytes()
    items=[];blocked=[]
    for q in records(json.loads(raw.decode("utf-8-sig"))):
        identity={"id":q["id"],"source":SOURCE,"source_blob":source_blob(raw),"source_sha256":digest(q)}
        try:
            walk,n=draft(q)
            items.append({**identity,"fixture_sha256":digest(q["workbook_function_tests"][0]),
                          "modeled_events":n,"proposed_practice_walkthrough":walk,"execution_verified":False})
        except (Unsupported,ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError,BreakLoop,ContinueLoop) as e:
            blocked.append({**identity,"reason":str(e) or type(e).__name__})
    return {"schema":1,"publication_authorized":False,"items":items,"blocked":blocked}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    report=build()
    with args.output.open("xb") as out:out.write(gzip.compress(json.dumps(report,ensure_ascii=False,separators=(",",":")).encode(),mtime=0))
    print(json.dumps({"modeled":len(report["items"]),"blocked":len(report["blocked"]),
        "frames":sum(len(r["proposed_practice_walkthrough"]["frames"]) for r in report["items"])}))
