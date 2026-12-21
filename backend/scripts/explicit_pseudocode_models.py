"""Bounded model for explicitly supplied Python-semantics pseudocode.

Reuses the workbook AST model. No guest program is executed; printed values
are modeled and compared exactly with the existing source answer.
"""
import ast
from app.services.practice_walkthrough import validate_walkthrough
from scripts.build_dsa_teaching_traces import WorkbookModel,Unsupported,bounded,BreakLoop,ContinueLoop

class PseudocodeModel(WorkbookModel):
    def __init__(self):
        super().__init__()
        self.output=[]

    def expr(self,node):
        # Only the explicit additional operators in the supplied workbook.
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in ("strip","lower") and not node.args and not node.keywords:
            self.tick();value=self.expr(node.func.value)
            if type(value) is not str:raise Unsupported("string receiver")
            return bounded(str.strip(value) if node.func.attr=="strip" else str.lower(value))
        if isinstance(node,ast.ListComp):
            self.tick();return bounded(list(self.generate(node)))
        if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.Add,ast.Mult)):
            # Evaluate operands exactly once. Delegate numeric operations using
            # the same checked helper; allow bounded list concatenation/aliasing.
            from scripts.build_dsa_teaching_traces import binary
            self.tick();a,b=self.expr(node.left),self.expr(node.right)
            if isinstance(node.op,ast.Add) and type(a) is list and type(b) is list:
                return bounded(a+b)
            if isinstance(node.op,ast.Mult):
                seq,k=(a,b) if type(a) is list else (b,a)
                if type(seq) is list and type(k) is int:
                    if len(seq)*max(0,k)>512:raise Unsupported("list multiplication bound")
                    return bounded(seq*k)
            return binary(node.op,a,b)
        return super().expr(node)

    def block(self,nodes):
        for node in nodes:
            if (isinstance(node,ast.Expr) and isinstance(node.value,ast.Call)
                and isinstance(node.value.func,ast.Name) and node.value.func.id=="print"
                and not node.value.keywords):
                self.tick()
                text=" ".join(str(self.expr(x)) for x in node.value.args)
                if len(text)>180 or len(self.output)>=80:raise Unsupported("printed output bound")
                self.output.append(text)
                self.snapshot(node,"Model prints: "+text)
                cells=self.frames[-1]["cells"]
                cells.append({"label":"Printed line","value":text if text else "(empty)"})
            elif isinstance(node,ast.For) and node.orelse:
                self.tick();values=self.expr(node.iter)
                if type(values) not in (list,tuple,str):raise Unsupported("for-else input")
                for value in values:
                    self.tick();self.bind(node.target,value);self.snapshot(node,"Next loop value")
                    try:self.block(node.body)
                    except BreakLoop:break
                    except ContinueLoop:continue
                else:self.block(node.orelse)
            else:super().block([node])

def explicit_model(q):
    code=q.get("question_code")
    if (q.get("runtime")!="Python-like pseudocode; Python 3 semantics"
        or not isinstance(code,str) or not code.strip()):return None
    if len(code)>4000 or code.count("\n")>=150:raise Unsupported("source bound")
    tree=ast.parse(code)
    if not tree.body or sum(1 for _ in ast.walk(tree))>400:raise Unsupported("AST bound")
    m=PseudocodeModel()
    m.snapshot(tree.body[0],"Before the first statement")
    m.block(tree.body)
    answer=q.get("correct_answer")
    if not isinstance(answer,str) or "\n".join(m.output)!=answer:raise Unsupported("modeled output disagrees with source")
    frames=m.frames;n=len(frames)
    if n>80:
        picks=[i*(n-1)//79 for i in range(80)];previous=-1;sample=[]
        for i in picks:
            f=dict(frames[i])
            if i-previous>1:f["caption"]=f"Sampled event {i+1}; {i-previous-1} intermediate events omitted. "+f["caption"]
            sample.append(f);previous=i
        frames=sample
    result={"version":"practice-walkthrough-v1","review_status":"UNVERIFIED","title":"Trace the supplied pseudocode",
            "answer":answer,"frames":frames,"complexity":None,"source":{"language":"python","code":code}}
    if validate_walkthrough(result,answer,expected_status="UNVERIFIED") is None:raise Unsupported("walkthrough bounds")
    return result
