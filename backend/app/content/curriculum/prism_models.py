"""PRISM's bounded domain teaching models, not a session engine or grader.

Returns exact labeled mathematical states for authored formative scenarios.
No persistence, registration, user scoring, bank access, execution or release
authority. A shared runtime owner must gate any solution-state reveal.
"""
from fractions import Fraction
from itertools import permutations
from math import comb, gcd, isqrt, lcm
from typing import Mapping

F = Fraction

def _int(x, *, lo=-10**6, hi=10**6):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("integer outside authored model bounds")
    return x

def _pos(x):
    return _int(x, lo=1)

def _ints(value, n, *, positive=False):
    if not isinstance(value, (list, tuple)) or len(value) != n:
        raise ValueError("unexpected number of values")
    return [(_pos(x) if positive else _int(x)) for x in value]

def _rate(x):
    return F(_int(x, lo=0, hi=100), 100)

def _sqrt(x):
    if x < 0:
        raise ValueError("negative radicand")
    r = isqrt(x)
    if r*r != x:
        return f"sqrt({x})"
    return r

def _state(*pairs):
    """Exact intermediate values, as canonical fraction strings (never floats)."""
    return [{"label": label, "value": str(value)} for label,value in pairs]

def quantitative_model(key: str, p: Mapping) -> list[dict]:
    """Finite, exact reference states; inputs are bounded authored fixtures."""
    if key == "fractions":
        (a,b),(c,d)=p["fractions"]
        a,c=_int(a),_int(c); b,d=_pos(b),_pos(d)
        common=lcm(b,d); left=a*(common//b); right=c*(common//d)
        return _state(("Common denominator",common),("First numerator",left),("Second numerator",right),("Sum",F(left+right,common)))
    if key == "lcm":
        a,b=_ints(p["numbers"],2,positive=True)
        return _state(("Greatest common divisor",gcd(a,b)),("Least common multiple",lcm(a,b)))
    if key == "powers":
        base=_int(p["base"]); exp=_int(p.get("target_exponent",-3),lo=-12,hi=12)
        if base==0 and exp<=0: raise ValueError("zero base with nonpositive exponent")
        return _state(("Base",base),("Exponent",exp),("Power",F(base)**exp))
    if key == "ratio":
        total=_pos(p["total"]);a,b=_ints(p["ratio"],2,positive=True)
        part=F(total,a+b)
        return _state(("Total parts",a+b),("Value per part",part),("First share",a*part),("Second share",b*part))
    if key == "profit":
        c=_pos(p["cost"]);s=_int(p["selling"],lo=0)
        return _state(("Signed profit",s-c),("Cost denominator",c),("Profit percent",F(100*(s-c),c)))
    if key == "compound":
        principal=_pos(p["principal"]); rate=_rate(p["rate"]); n=_int(p["periods"],lo=0,hi=24)
        return _state(*[(f"Balance after period {i}",principal*(1+rate)**i) for i in range(n+1)],("Interest",principal*((1+rate)**n-1)))
    if key == "weighted":
        a,b=_ints(p["sizes"],2,positive=True);x,y=_ints(p["means"],2)
        return _state(("First total",a*x),("Second total",b*y),("Combined count",a+b),("Combined mean",F(a*x+b*y,a+b)))
    if key == "ages":
        a,b=_ints(p["ratio"],2,positive=True); d=_pos(p["difference"])
        if b<=a: raise ValueError("expected younger:older ratio")
        k=F(d,b-a)
        return _state(("Age per part",k),("Younger age",a*k),("Older age",b*k))
    if key == "mixture":
        a,b=_ints(p["volumes"],2,positive=True);x,y=map(_rate,p["concentrations"])
        unit=p.get("volume_unit","volume units")
        if not isinstance(unit,str) or not unit or len(unit)>16:
            raise ValueError("invalid authored volume unit")
        return _state((f"First pure-solute equivalent ({unit})",a*x),
                      (f"Second pure-solute equivalent ({unit})",b*y),
                      (f"Total volume ({unit})",a+b),
                      ("Combined concentration (percent)",100*(a*x+b*y)/(a+b)))
    if key == "partnership":
        a,b=_ints(p["capital"],2,positive=True);m,n=_ints(p["months"],2,positive=True); profit=_pos(p["profit"])
        x,y=a*m,b*n
        return _state(("First capital-time weight",x),("Second capital-time weight",y),("First share",F(profit*x,x+y)),("Second share",F(profit*y,x+y)))
    if key == "work":
        a,b=_ints(p["times"],2,positive=True);rate=F(1,a)+F(1,b)
        unit=p.get("time_unit","time units")
        if not isinstance(unit,str) or unit not in {"days","hours"}:
            raise ValueError("unsupported authored work time unit")
        return _state((f"First rate (jobs/{unit})",F(1,a)),(f"Second rate (jobs/{unit})",F(1,b)),
                      (f"Combined rate (jobs/{unit})",rate),(f"Completion time ({unit})",1/rate))
    if key == "pipes":
        a,b=_pos(p["fill_hours"]),_pos(p["drain_hours"]);rate=F(1,a)-F(1,b)
        unit=p.get("rate_unit","tank/hour")
        if unit!="tank/hour":
            raise ValueError("unsupported authored tank-rate unit")
        return _state((f"Inflow ({unit})",F(1,a)),(f"Outflow ({unit})",F(-1,b)),
                      (f"Net rate ({unit})",rate),("Fill time (hours)",1/rate if rate>0 else "cannot fill from empty"))
    if key == "speed":
        a,b=_ints(p["distances"],2,positive=True);x,y=_ints(p["speeds"],2,positive=True);t,u=F(a,x),F(b,y)
        distance_unit=p.get("distance_unit","distance units")
        speed_unit=p.get("speed_unit","distance units/hour")
        compatible={"km":("km/h","h"),"m":("m/s","s")}
        if (not isinstance(distance_unit,str) or distance_unit not in compatible
                or speed_unit!=compatible[distance_unit][0]):
            raise ValueError("distance and speed units must use a supported matching pair")
        time_unit=compatible[distance_unit][1]
        return _state((f"First travel time ({time_unit})",t),(f"Second travel time ({time_unit})",u),
                      (f"Total distance ({distance_unit})",a+b),(f"Average speed ({speed_unit})",F(a+b)/(t+u)))
    if key == "train":
        a,b,x=_pos(p["train_m"]),_int(p["platform_m"],lo=0),_pos(p["speed_mps"])
        return _state(("Clearance distance",a+b),("Seconds",F(a+b,x)))
    if key == "progression":
        a,d,n=_int(p["first"]),_int(p["difference"]),_int(p["index"],lo=1,hi=10000)
        return _state(("Transitions",n-1),("Nth term",a+(n-1)*d))
    if key == "quadratic":
        a,b,c=_ints(p["coefficients"],3)
        if a==0:raise ValueError("leading coefficient must be nonzero")
        d=b*b-4*a*c
        if d<0:return _state(("Discriminant",d),("Real roots","none"))
        r=_sqrt(d)
        if isinstance(r,str):return _state(("Discriminant",d),("Exact real roots",f"({-b} +/- {r}) / ({2*a})"))
        return _state(("Discriminant",d),("First root",F(-b-r,2*a)),("Second root",F(-b+r,2*a)))
    if key == "pythagorean":
        a,b=_ints(p["legs"],2,positive=True)
        return _state(("Sum of square areas",a*a+b*b),("Hypotenuse",_sqrt(a*a+b*b)))
    if key == "rectangle":
        a,b=_pos(p["length"]),_pos(p["width"])
        return _state(("Perimeter",2*(a+b)),("Area",a*b))
    if key == "coordinate":
        if len(p["points"])!=2:raise ValueError("two points required")
        (x,y),(u,v)=(_ints(pt,2) for pt in p["points"])
        return _state(("Horizontal difference",u-x),("Vertical difference",v-y),("Distance",_sqrt((u-x)**2+(v-y)**2)),("Midpoint x",F(x+u,2)),("Midpoint y",F(y+v,2)))
    if key == "combinations":
        n=_int(p["n"],lo=0,hi=100);r=_int(p["r"],lo=0,hi=100)
        if r>n:raise ValueError("require r <= n")
        return _state(("Unordered selections",comb(n,r)))
    if key == "probability":
        r=_int(p["red"],lo=0);b=_int(p["blue"],lo=0)
        if r+b<2 or p["draws"]!=2:raise ValueError("two draws require at least two items")
        a=F(r,r+b);c=F(r-1,r+b-1) if r else "undefined"
        return _state(("First red probability",a),("Conditional second red probability",c),("Both red probability",a*c if r else F(0)))
    if key == "table":
        a,b=_ints(p["counts"][0],2);c,d=_ints(p["counts"][1],2)
        if min(a,b,c,d)<0:raise ValueError("negative counts")
        labels=p.get("rows",["First row","Second row"])
        if not isinstance(labels,list) or len(labels)!=2 or any(not isinstance(x,str) or not x or len(x)>80 for x in labels):raise ValueError("invalid row labels")
        x,y=labels
        return _state((f"{x} total",a+b),(f"{y} total",c+d),("All passes",a+c),(f"{x} pass percent",F(100*a,a+b) if a+b else "undefined"),(f"{y} pass percent",F(100*c,c+d) if c+d else "undefined"),(f"{x} share of all passes percent",F(100*a,a+c) if a+c else "undefined"))
    if key == "estimate":
        price,qty=_pos(p["price"]),_pos(p["quantity"]); rate=_rate(p["discount_percent"]);total=price*qty
        return _state(("Before discount",total),("Discount",total*rate),("After discount",total*(1-rate)))
    raise ValueError("unrecognized PRISM model")

def valid_arrangements(entities, seats, constraints):
    """Enumerate a small authored board; supports linear and explicit circular clues.

    Does not make one arbitrary arrangement authoritative. A query can be unique
    even if the whole board is not. Max eight entities, no arbitrary executable
    predicates or access to private assessment materials.
    """
    if not isinstance(entities,list) or not isinstance(seats,list) or not 1<=len(entities)==len(seats)<=8:
        raise ValueError("board must have 1–8 entities and seats")
    if any(not isinstance(e,str) or not e or len(e)>80 for e in entities) or len(set(entities))!=len(entities):
        raise ValueError("unique named entities required")
    if any(type(s) is not int for s in seats) or seats!=list(range(seats[0],seats[0]+len(seats))):
        raise ValueError("seats must be consecutive integers")
    if not isinstance(constraints,list) or len(constraints)>40:raise ValueError("invalid clue count")
    unary={"fixed","not_fixed"}; binary={"before","immediate_left","opposite","clockwise_next"}
    for c in constraints:
        if not isinstance(c,dict):raise ValueError("invalid clue")
        kind=c.get("kind")
        if kind in unary:
            if c.get("entity") not in entities or type(c.get("seat")) is not int or c["seat"] not in seats:raise ValueError("invalid unary clue")
        elif kind in binary:
            if c.get("left") not in entities or c.get("right") not in entities or c["left"]==c["right"]:raise ValueError("invalid binary clue")
            if kind=="opposite" and len(seats)%2:raise ValueError("opposite requires even seat count")
        else:raise ValueError("unknown clue")
    def obey(a,c):
        k=c["kind"]
        if k=="fixed":return a[c["entity"]]==c["seat"]
        if k=="not_fixed":return a[c["entity"]]!=c["seat"]
        left,right=a[c["left"]],a[c["right"]]
        if k=="before":return left<right
        if k=="immediate_left":return right-left==1
        if k=="opposite":return (right-left)%len(seats)==len(seats)//2
        return (right-left)%len(seats)==1
    boards=[]
    for order in permutations(seats):
        board=dict(zip(entities,order))
        if all(obey(board,c) for c in constraints):boards.append(board)
    return boards

def query_seat(boards,seat):
    """Return distinct occupants; zero=contradictory, >1=ambiguous."""
    return sorted({e for b in boards for e,s in b.items() if s==seat})

def arithmetic_series_next(terms):
    """Uniqueness only within the explicitly stated constant-difference family."""
    if not isinstance(terms,list) or not 2<=len(terms)<=30:raise ValueError("need 2–30 terms")
    t=[_int(x) for x in terms];differences=[b-a for a,b in zip(t,t[1:])]
    if len(set(differences))!=1:raise ValueError("not a constant-difference series")
    return t[-1]+differences[0]

def evidence_span(passage,start,end,quote):
    """Validate literal character offsets; never claim entailment from a substring."""
    if not isinstance(passage,str) or len(passage)>20000 or not isinstance(quote,str) or not quote:
        raise ValueError("invalid text")
    if type(start) is not int or type(end) is not int or not 0<=start<end<=len(passage):
        raise ValueError("invalid offsets")
    return passage[start:end]==quote
