"""Bounded teaching model for the repository's Python-like pseudocode drafts.

No exec/eval/compile, imports, reflection, host IO or learner-provided programs.
Only the explicit AST subset below is modeled. Output agreement is not a
native/runtime judge, nor independent content approval.
"""
import argparse
import ast
import gzip
import json
import operator
from pathlib import Path
from app.services.practice_walkthrough import validate_walkthrough
from app.services.question_release import digest
from scripts.parametric_review_handoff import source_blob
from scripts.question_visual_rollout import ROOT,records

SOURCE="app/data/intake/questions _json_files/pseudocode_generated_v2.json"
MAX_EVENTS=80


class Unsupported(ValueError):pass
class BreakLoop(Exception):pass
class ContinueLoop(Exception):pass
class ReturnValue(Exception):
    def __init__(self,value):self.value=value


class Model:
    def __init__(self):
        self.env={}
        self.frames=[]
        self.output=[]
        self.budget=10_000
        self.functions={}
        self.calls=[]

    def tick(self):
        self.budget-=1
        if self.budget<0:
            raise Unsupported("model step budget")

    def bounded(self,value,depth=0):
        if type(value) is int and abs(value)<=10**9 or type(value) is bool:
            return value
        if type(value) is str and len(value)<=128:
            return value
        if type(value) is list and len(value)<=32 and depth<2:
            for item in value:self.bounded(item,depth+1)
            return value
        raise Unsupported("unsupported or oversized value")

    def expr(self,node):
        self.tick()
        if isinstance(node,ast.Constant):
            return self.bounded(node.value)
        if isinstance(node,ast.Name) and node.id in self.env:
            return self.env[node.id]
        if isinstance(node,ast.List):
            return self.bounded([self.expr(x) for x in node.elts])
        if isinstance(node,ast.BinOp):
            a,b=self.expr(node.left),self.expr(node.right)
            ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}
            fn=ops.get(type(node.op))
            if fn is None:raise Unsupported("unsupported operator")
            # Prevent large allocations before Python performs an operation.
            if type(node.op) is ast.Mult and (type(a) in (str,list) or type(b) in (str,list)):
                raise Unsupported("sequence multiplication")
            return self.bounded(fn(a,b))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
            return self.bounded(-self.expr(node.operand))
        if isinstance(node,ast.Compare) and len(node.ops)==1:
            a,b=self.expr(node.left),self.expr(node.comparators[0])
            ops={ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,
                 ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.In:lambda x,y:x in y}
            fn=ops.get(type(node.ops[0]))
            if fn is not None:return fn(a,b)
        if isinstance(node,ast.Subscript):
            value=self.expr(node.value)
            if isinstance(node.slice,ast.Slice):
                sl=node.slice
                ix=slice(*(self.expr(x) if x is not None else None for x in (sl.lower,sl.upper,sl.step)))
            else:ix=self.expr(node.slice)
            return self.bounded(value[ix])
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
            args=[self.expr(x) for x in node.args]
            if node.func.id=="len" and len(args)==1 and type(args[0]) in (list,str):
                return len(args[0])
            if node.func.id in self.functions:
                return self.call(node.func.id,args)
            if node.func.id=="range" and 1<=len(args)<=3 and all(type(x) is int for x in args):
                r=range(*args)
                if len(r)>64:raise Unsupported("range limit")
                return list(r)
        raise Unsupported("unsupported expression: "+type(node).__name__)

    def call(self,name,args):
        fn=self.functions[name]
        if len(args)!=1 or len(self.calls)>=16 or type(args[0]) is not int:
            raise Unsupported("call boundary")
        old=self.env
        self.env={fn.args.args[0].arg:self.bounded(args[0])}
        self.calls.append(f"{name}({args[0]})")
        try:
            self.snapshot(fn,"Enter modeled function")
            self.block(fn.body)
            raise Unsupported("function needs explicit return")
        except ReturnValue as done:
            return done.value
        finally:
            self.calls.pop()
            self.env=old

    def bind(self,target,value):
        value=self.bounded(value)
        if isinstance(target,ast.Name) and not target.id.startswith("__") and len(target.id)<=64:
            if target.id not in self.env and len(self.env)>=10:raise Unsupported("binding limit")
            self.env[target.id]=value
            return
        if isinstance(target,ast.Subscript):
            collection=self.expr(target.value)
            index=self.expr(target.slice)
            if type(collection) is not list or type(index) is not int:raise Unsupported("unsupported target")
            # Avoid cyclic mutable values from arbitrary ASTs.
            if type(value) is list:raise Unsupported("nested list assignment")
            collection[index]=value
            return
        raise Unsupported("unsupported assignment target")

    def snapshot(self,node,caption):
        if len(self.frames)>=3000:raise Unsupported("model event limit")
        cells=[{"label":k,"value":repr(v)} for k,v in self.env.items()]
        if self.calls:cells.append({"label":"modeled call depth","value":str(len(self.calls))})
        if self.calls:cells.append({"label":"current modeled call","value":self.calls[-1]})
        if self.output:cells.append({"label":"printed output","value":"\n".join(self.output)})
        if not cells:cells=[{"label":"State","value":"No bindings yet"}]
        if any(len(c["value"])>180 for c in cells):raise Unsupported("visual cell limit")
        self.frames.append({"layout":"relation","caption":caption,"cells":cells,"source_line":node.lineno})

    def block(self,nodes):
        for node in nodes:
            self.tick()
            if isinstance(node,ast.Assign) and len(node.targets)==1:
                self.bind(node.targets[0],self.expr(node.value))
                self.snapshot(node,"After assignment")
            elif isinstance(node,ast.FunctionDef):
                args=node.args
                if (self.calls or node.decorator_list or node.returns or args.posonlyargs
                    or len(args.args)!=1 or args.args[0].annotation or args.vararg or args.kwarg
                    or args.kwonlyargs or args.defaults or node.name in self.functions
                    or node.name in ("print","range","len")):
                    raise Unsupported("unsupported function declaration")
                self.functions[node.name]=node
                self.snapshot(node,"Function definition; body runs only with a modeled call")
            elif isinstance(node,ast.Return):
                if not self.calls or node.value is None:raise Unsupported("unsupported return")
                value=self.expr(node.value)
                self.snapshot(node,"Return value: "+repr(value))
                raise ReturnValue(value)
            elif isinstance(node,ast.If):
                condition=bool(self.expr(node.test))
                self.snapshot(node,"Condition is "+("true" if condition else "false"))
                self.block(node.body if condition else node.orelse)
            elif isinstance(node,(ast.For,ast.While)) and not node.orelse:
                values=iter(self.expr(node.iter)) if isinstance(node,ast.For) else None
                while True:
                    self.tick()
                    if values is not None:
                        try:value=next(values)
                        except StopIteration:break
                        self.bind(node.target,value)
                        self.snapshot(node,"Next loop value")
                    else:
                        condition=bool(self.expr(node.test))
                        self.snapshot(node,"Loop condition is "+("true" if condition else "false"))
                        if not condition:break
                    try:self.block(node.body)
                    except BreakLoop:break
                    except ContinueLoop:continue
            elif isinstance(node,ast.Break):
                self.snapshot(node,"Break leaves the loop")
                raise BreakLoop()
            elif isinstance(node,ast.Continue):
                self.snapshot(node,"Continue skips the remaining loop body")
                raise ContinueLoop()
            elif (isinstance(node,ast.Expr) and isinstance(node.value,ast.Call)
                  and isinstance(node.value.func,ast.Name) and node.value.func.id=="print" and not node.value.keywords):
                self.output.append(" ".join(str(self.expr(x)) for x in node.value.args))
                self.snapshot(node,"Printed value")
            else:raise Unsupported("unsupported statement: "+type(node).__name__)


def draft(q):
    prompt=q.get("question","")
    prefix="What is the output of the following code?\n\n"
    if not isinstance(prompt,str) or not prompt.startswith(prefix):raise Unsupported("no exact code block")
    code=prompt[len(prefix):]
    if len(code)>2000 or code.count("\n")>=80:raise Unsupported("source size")
    tree=ast.parse(code,mode="exec")
    if sum(1 for _ in ast.walk(tree))>200:raise Unsupported("AST budget")
    model=Model()
    model.block(tree.body)
    answer=q.get("correct_answer")
    if not isinstance(answer,str) or "\n".join(model.output)!=answer:raise Unsupported("source answer mismatch")
    # The bounded display samples long traces. Keep first and last events
    # and explicitly identify skipped intermediate states; never imply full
    # consecutive execution when a portion is omitted.
    frames=model.frames
    if len(frames)>MAX_EVENTS:
        indices=[i*(len(frames)-1)//(MAX_EVENTS-1) for i in range(MAX_EVENTS)]
        frames=[]
        previous=-1
        for ix in indices:
            f={**model.frames[ix]}
            if ix-previous>1:
                f["caption"]=f"Sampled model event {ix+1}; {ix-previous-1} intermediate events omitted. "+f["caption"]
            frames.append(f)
            previous=ix
    result={"version":"practice-walkthrough-v1","review_status":"UNVERIFIED","title":"Walk through the supplied pseudocode",
            "answer":answer,"frames":frames,"complexity":None,"source":{"language":"python","code":code}}
    if validate_walkthrough(result,answer,expected_status="UNVERIFIED") is None:raise Unsupported("invalid walkthrough")
    return result


def build(root=ROOT):
    raw=(root/SOURCE).read_bytes()
    items=[];blocked=[]
    for q in records(json.loads(raw.decode("utf-8-sig"))):
        identity={"id":q["id"],"source":SOURCE,"source_blob":source_blob(raw),"source_sha256":digest(q)}
        try:
            items.append({**identity,"proposed_practice_walkthrough":draft(q),"execution_verified":False})
        except (Unsupported,ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError,BreakLoop,ContinueLoop,ReturnValue) as e:
            blocked.append({**identity,"reason":str(e) or type(e).__name__})
    return {"schema":1,"publication_authorized":False,"items":items,"blocked":blocked}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    data=build()
    with args.output.open("xb") as f:
        raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()
        f.write(gzip.compress(raw,mtime=0) if args.output.suffix==".gz" else raw)
    print(json.dumps({"modeled":len(data["items"]),"blocked":len(data["blocked"]),
                      "frames":sum(len(q["proposed_practice_walkthrough"]["frames"]) for q in data["items"])},indent=2))
