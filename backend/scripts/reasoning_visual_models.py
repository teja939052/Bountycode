"""Exact-source reasoning recipes, operator-only. No AI-written grading keys.

Only fully matched prompt grammars are modeled. A calculated result must
agree with the existing source answer; disagreement is quarantined.
"""
import re
import math
from datetime import date
from fractions import Fraction
from itertools import permutations
from app.services.practice_visuals import frame

class ModelMismatch(ValueError):pass

def scene(caption, cells, layout="relation"):
    f={"caption":caption,"layout":layout,"cells":[{"label":str(k),"value":str(v)} for k,v in cells]}
    if frame(f) is None:raise ModelMismatch("frame bounds")
    return f

def array(caption,values):
    return scene(caption,[(i+1,x) for i,x in enumerate(values)],"array")

def answer_text(q):
    return str(q.get("correct_answer",q.get("answer_text",q.get("answer","")))).strip()

def check(q,actual):
    expected=answer_text(q)
    if expected!=str(actual):raise ModelMismatch("calculated answer disagrees with source")
    return actual

def positions(q):
    prompt=q["question"]
    m=re.fullmatch(r"([A-Z][a-z]+(?:, [A-Z][a-z]+){5}) (sit in a row facing north, numbered left to right|have interviews Monday through Saturday, in chronological order|occupy floors 1–6, numbered bottom to top|finish a race in positions 1–6), one per position\. (.+) Who occupies position ([1-6])\?",prompt)
    if not m:return None
    people=m[1].split(", ");target=int(m[4])
    if len(set(people))!=6:return None
    rules=[]
    for clause in m[3].removesuffix(".").split(". "):
        before=re.fullmatch(r"([A-Za-z]+) is before ([A-Za-z]+)",clause)
        after=re.fullmatch(r"([A-Za-z]+) is exactly ([1-5]) position\(s\) after ([A-Za-z]+)",clause)
        if before:a,b=before.groups();distance=None
        elif after:a,d,b=after.groups();distance=int(d)
        else:return None
        if a not in people or b not in people or a==b:return None
        rules.append((a,b,distance,clause))
    if not 1<=len(rules)<=20:return None
    neutral=[array("Six positions, one person per position",["?"]*6),
             scene("People",[(i+1,p) for i,p in enumerate(people)],"array")]
    neutral.extend(scene("Given constraints",[(f"Clue {i+1}",r[3]) for i,r in enumerate(rules[j:j+6],j)],"flow") for j in range(0,len(rules),6))
    candidates=[dict(zip(order,range(1,7))) for order in permutations(people)]
    solution=[scene("Start with all possible arrangements",[("Candidates",len(candidates))])]
    for a,b,d,clause in rules:
        candidates=[p for p in candidates if (p[a]<p[b] if d is None else p[a]-p[b]==d)]
        if not candidates:raise ModelMismatch("constraints inconsistent")
        values=[]
        for i in range(1,7):
            possible=sorted({name for p in candidates for name,pos in p.items() if pos==i})
            values.append("/".join(possible))
        solution.append(scene("Apply: "+clause,[(f"Position {i+1}",v) for i,v in enumerate(values)]+[("Remaining arrangements",len(candidates))],"array"))
    if len(candidates)!=1:raise ModelMismatch("not uniquely determined")
    order=sorted(candidates[0],key=candidates[0].get)
    check(q,order[target-1])
    solution.append(array("Unique arrangement; inspect position "+str(target),order))
    return "constraint_elimination",neutral,solution

def direction(q):
    m=re.fullmatch(r"Walk (\d+) m north, (\d+) m east and (\d+) m south\. What is the straight-line distance, expressed as an unsimplified square root\?",q["question"])
    if not m:return None
    n,e,s=map(int,m.groups())
    check(q,f"√{(n-s)**2+e**2} m")
    neutral=[scene("Given route",[("North",f"{n} m"),("East",f"{e} m"),("South",f"{s} m")],"flow")]
    solution=[scene("Start at the origin",[("East","0 m"),("North","0 m")]),
              scene("Move north",[("East","0 m"),("North",f"{n} m")]),
              scene("Move east",[("East",f"{e} m"),("North",f"{n} m")]),
              scene("Move south",[("East",f"{e} m"),("North",f"{n-s} m")]),
              scene("Use perpendicular displacement",[("East²",e*e),("North²",(n-s)**2),("Distance",f"√{(n-s)**2+e**2} m")])]
    extent=max(n,e,abs(n-s),1)
    for item,(x,y) in zip(solution,[(0,0),(0,n),(e,n),(e,n-s),(e,n-s)]):
        item["visual"]={"kind":"coordinates","x":x,"y":y,"extent":extent}
    return "coordinate_displacement",neutral,solution

def ranking(q):
    m=re.fullmatch(r"In a row of (\d+) people, A is (\d+)(?:th|st|nd|rd) from the left and B is (\d+)(?:th|st|nd|rd) from the right\. How many people stand strictly between them\?",q["question"])
    if not m:return None
    n,a,b=map(int,m.groups())
    if not 1<=a<=n or not 1<=b<=n or a==n+1-b:return None
    bleft=n+1-b;actual=abs(bleft-a)-1
    check(q,actual)
    return "rank_conversion",[scene("Opposite counting directions",[("People",n),("A from left",a),("B from right",b)])],[
        scene("Convert both ranks to the left",[("A",a),("B",bleft)]),
        scene("Exclude both endpoints",[("Distance in positions",abs(bleft-a)),("People between",actual)])]

def letter(q):
    m=re.fullmatch(r"Continue the fixed-step alphabet sequence \(wrap after Z\): ([A-Z](?:, [A-Z]){2,10}), __\.",q["question"])
    if not m:return None
    values=m[1].split(", ");indices=[ord(x)-65 for x in values]
    steps=[(b-a)%26 for a,b in zip(indices,indices[1:])]
    if len(set(steps))!=1:return None
    result=chr((indices[-1]+steps[0])%26+65);check(q,result)
    return "alphabet_step",[array("Given alphabet sequence",values+["?"])],[
        array("Zero-based alphabet positions",indices),
        array("Forward steps with wraparound",steps),
        array("Extend the fixed step",values+[result])]

def encoding(q):
    m=re.fullmatch(r"A code reverses a word and then advances every letter by (\d+) alphabet positions, wrapping after Z\. Encode ([A-Z]{1,12})\.",q["question"])
    if not m:return None
    shift=int(m[1]);word=m[2];rev=word[::-1];out="".join(chr((ord(x)-65+shift)%26+65) for x in rev)
    check(q,out)
    return "letter_transform",[array("Original word",word),scene("Given operation order",[("First","Reverse"),("Second",f"Advance {shift} positions")],"flow")],[
        array("Reverse the word",rev),array("Shift each reversed letter",[f"{a} → {b}" for a,b in zip(rev,out)]),array("Encoded word",out)]

def series(q):
    m=re.fullmatch(r"(Find the next term under a constant second-difference rule|Complete the sequence)[: ]+(-?\d+(?:, -?\d+){2,10}), __\.",q["question"])
    if not m:return None
    a=[int(x) for x in m[2].split(", ")]
    if m[1].startswith("Find"):
        differences=[b-c for c,b in zip(a,a[1:])]
        second=[b-c for c,b in zip(differences,differences[1:])]
        if len(second)<2 or len(set(second))!=1:return None
        nextdiff=differences[-1]+second[0];actual=a[-1]+nextdiff
        model=[array("First differences",differences),array("Second differences",second),array("Extend the first difference",[differences[-1],nextdiff])]
        kind="second_difference"
    else:
        if any(x==0 for x in a[:-1]):return None
        mult=[Fraction(b,c) for c,b in zip(a,a[1:])]
        if len(mult)<3 or any(x.denominator!=1 for x in mult) or any(y-x!=1 for x,y in zip(mult,mult[1:])):return None
        actual=a[-1]*(mult[-1]+1)
        # This prompt doesn't explicitly specify a rule; agreement is a
        # plausible pattern under the stated assumption, not unique proof.
        model=[array("Assumed pattern: successive multipliers increase by one",mult),array("Continue this assumed rule",[mult[-1],mult[-1]+1])]
        kind="assumed_multiplier_pattern"
    check(q,actual)
    return kind,[array("Given sequence",a+["?"])],model+[array("Next term under this rule",a+[actual])]

def clock(q):
    m=re.fullmatch(r"Find the smaller angle between clock hands at (\d{1,2}):(\d{2})\.",q["question"])
    if not m:return None
    h,mn=map(int,m.groups())
    if not 1<=h<=12 or not 0<=mn<60:return None
    ah=Fraction((h%12)*60+mn,2);am=6*mn;delta=abs(ah-am);res=min(delta,360-delta)
    def degrees(x):return f"{float(x):g}°"
    check(q,degrees(res))
    neutral=scene("Clock time",[("Hour",h),("Minute",mn)])
    first=scene("Angles clockwise from 12",[("Hour hand",degrees(ah)),("Minute hand",degrees(am))])
    second=scene("Choose shorter arc",[("Difference",degrees(delta)),("Other arc",degrees(360-delta)),("Smaller angle",degrees(res))])
    for item in (first,second):
        item["visual"]={"kind":"clock","hour":float(ah),"minute":am}
    return "clock_angle",[neutral],[first,second]

def calendar(q):
    m=re.fullmatch(r"(\d{4}-\d{2}-\d{2}) is a (Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\. What weekday is (\d+) days later\?",q["question"])
    if not m:return None
    days=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];n=int(m[3]);d=date.fromisoformat(m[1])
    if days[d.weekday()]!=m[2]:raise ModelMismatch("stated weekday inconsistent")
    actual=days[(d.weekday()+n)%7];check(q,actual)
    return "calendar_modulo",[scene("Starting weekday and duration",[("Date",m[1]),("Weekday",m[2]),("Days",n)])],[
        scene("Full weeks and remaining days",[("Weeks",n//7),("Remainder",n%7)]),
        array("Advance only remaining weekdays",[days[(d.weekday()+i)%7] for i in range(n%7+1)]),
        scene("Result",[("Weekday",actual)])]

def percentage(q):
    m=re.fullmatch(r"A subscription price is increased by (\d+)% and then reduced by (\d+)%. The final price is Rs ([\d,]+)\. What was the original price\?",q["question"])
    if not m:return None
    a,b=int(m[1]),int(m[2]);final=int(m[3].replace(",",""))
    factor=Fraction(100+a,100)*Fraction(100-b,100)
    if factor<=0:return None
    original=Fraction(final,1)/factor
    check(q,original)
    return "successive_percentage",[scene("Two percentage changes",[("Increase",f"{a}%"),("Reduction",f"{b}%"),("Final price",final)],"flow")],[
        scene("Multipliers",[("Increase",Fraction(100+a,100)),("Reduction",Fraction(100-b,100))]),
        scene("Combined multiplier",[("Factor",factor)]),
        scene("Undo combined change",[("Final",final),("Original",original)])]

def numeric_templates(q):
    """Exact templates using rational arithmetic; preserve the given units."""
    prompt=q["question"]
    def numbers(pattern):
        match=re.fullmatch(pattern,prompt)
        if match:
            vals=tuple(map(int,match.groups()))
            if all(0<=v<=10**9 for v in vals):return vals
        return None
    def result(kind,given,steps,actual):
        check(q,actual)
        return kind,[scene("Given quantities",given)],[
            scene(caption,values) for caption,values in steps]+[scene("Calculated result",[("Answer",actual)])]
    if (v:=numbers(r"A monthly allowance of Rs (\d+) increases by (\d+)%\. What is the new allowance\?")):
        a,p=v;increase=Fraction(a*p,100)
        return result("percentage_increase",[("Allowance",a),("Increase (%)",p)],
          [("Compute the increase",[("Increase",increase)]),("Add to original",[("Original",a),("Increase",increase)])],a+increase)
    if (v:=numbers(r"A shop lists a bag at Rs (\d+) and offers a (\d+)% discount\. Find the selling price\.")):
        a,p=v
        if p>100:return None
        discount=Fraction(a*p,100)
        return result("percentage_discount",[("List price",a),("Discount (%)",p)],
          [("Compute discount",[("Discount",discount)]),("Subtract from list price",[("Original",a),("Discount",discount)])],a-discount)
    if (v:=numbers(r"Two teams share (\d+) tasks in the ratio (\d+):(\d+)\. How many tasks does the first team receive\?")) or (v:=numbers(r"Divide Rs (\d+) between A and B in ratio (\d+):(\d+)\. What is A’s share\?")):
        total,a,b=v
        if a+b==0:return None
        part=Fraction(total,a+b)
        return result("ratio_share",[("Total",total),("A parts",a),("B parts",b)],
          [("Find one equal part",[("Total parts",a+b),("One part",part)]),("Multiply by A parts",[("A parts",a),("One part",part)])],part*a)
    if (v:=numbers(r"Find the HCF of (\d+) and (\d+)\.")) or (v:=numbers(r"Find the LCM of (\d+) and (\d+)\.")):
        a,b=v
        if min(a,b)<=0:return None
        x,y=a,b;steps=[]
        while y:
            steps.append(("Euclidean remainder",[("Dividend",x),("Divisor",y),("Remainder",x%y)]));x,y=y,x%y
        lcm="LCM" in prompt
        if lcm:steps.append(("LCM is product divided by HCF",[("Product",a*b),("HCF",x)]))
        return result("euclidean_lcm" if lcm else "euclidean_hcf",[("First integer",a),("Second integer",b)],steps,a*b//x if lcm else x)
    if (v:=numbers(r"How many trailing zeros are in (\d+)!\?")):
        n,=v;factor=5;total=0;steps=[]
        while factor<=n:
            total+=n//factor;steps.append(("Count factors of five",[("Power",factor),("Count",n//factor),("Running total",total)]));factor*=5
        return result("factorial_zero_count",[("Factorial input",n)],steps,total)
    if (v:=numbers(r"What is the least nonnegative integer to add to (\d+) to make it divisible by (\d+)\?")):
        n,d=v
        if d==0:return None
        return result("modular_remainder",[("Integer",n),("Divisor",d)],[("Compute current remainder",[("Remainder",n%d)])],(-n)%d)
    if (v:=numbers(r"How many positive divisors does 2\^(\d+) × 3\^(\d+) have\?")):
        a,b=v
        return result("divisor_count",[("Exponent of 2",a),("Exponent of 3",b)],[("Independent exponent choices",[("2 choices",a+1),("3 choices",b+1)])],(a+1)*(b+1))
    if (v:=numbers(r"(\d+) workers finish a task in (\d+) days\. How many days would (\d+) equally efficient workers take\?")):
        a,d,b=v
        if b==0:return None
        return result("worker_days",[("Workers",a),("Days",d),("New workers",b)],[("Conserve worker-days",[("Total worker-days",a*d),("New workers",b)])],Fraction(a*d,b))
    if (v:=numbers(r"A completes a job in (\d+) days and B in (\d+) days\. How many days together\?")):
        a,b=v
        if min(a,b)==0:return None
        rate=Fraction(1,a)+Fraction(1,b)
        return result("combined_work_rate",[("A days",a),("B days",b)],
          [("Convert days to work per day",[("A",Fraction(1,a)),("B",Fraction(1,b))]),("Add rates",[("Combined rate",rate)])],1/rate)
    if (v:=numbers(r"A fair (\d+)-sided die numbered 1 through (\d+) is rolled\. What is the probability of a multiple of (\d+)\?")):
        n,m,d=v
        if not n or n!=m or not d:return None
        return result("probability_multiples",[("Outcomes",n),("Divisor",d)],[("Count favorable outcomes",[("Multiples through n",n//d),("Total outcomes",n)])],Fraction(n//d,n))
    if (v:=numbers(r"A bag has (\d+) red and (\d+) blue balls\. Two are drawn without replacement\. Find probability both are blue\.")):
        r,b=v;t=r+b
        if t<2 or b<2:return None
        p1=Fraction(b,t);p2=Fraction(b-1,t-1)
        return result("without_replacement",[("Red",r),("Blue",b)],
          [("First draw",[("Blue",b),("Total",t),("Probability",p1)]),("After one blue is removed",[("Blue",b-1),("Total",t-1),("Probability",p2)])],p1*p2)
    if (v:=numbers(r"A branch receives (\d+) applications and selects (\d+)\. Another receives (\d+) and selects (\d+)\. Find combined selection percentage\.")):
        a,b,c,d=v
        if a+c==0 or b>a or d>c:return None
        return result("weighted_selection",[("A applicants",a),("A selected",b),("B applicants",c),("B selected",d)],
          [("Pool counts, not percentages",[("Combined applicants",a+c),("Combined selected",b+d)])],Fraction((b+d)*100,a+c))
    if (v:=numbers(r"A merchant sells an item for Rs (\d+) at (\d+)% profit\. Find its cost price\.")):
        price,p=v;factor=Fraction(100+p,100)
        return result("reverse_profit",[("Selling price",price),("Profit (%)",p)],[("Undo profit multiplier",[("Multiplier",factor)])],price/factor)
    if (v:=numbers(r"An item costs Rs (\d+)\. It is marked up by (\d+)% and discounted by (\d+)%\. Find the profit percentage\.")):
        cost,m,d=v
        if not cost or d>100:return None
        marked=Fraction(cost*(100+m),100);sold=marked*Fraction(100-d,100)
        return result("markup_discount",[("Cost",cost),("Markup (%)",m),("Discount (%)",d)],
          [("Apply markup",[("Marked price",marked)]),("Apply discount",[("Selling price",sold)]),("Compare with cost",[("Profit",sold-cost),("Cost",cost)])],Fraction((sold-cost)*100,cost))
    if (v:=numbers(r"Two vehicles start (\d+) km apart and travel toward each other at (\d+) and (\d+) km/h\. When do they meet in hours\?")):
        d,a,b=v
        if not a+b:return None
        return result("closing_speed",[("Distance",d),("Speed A",a),("Speed B",b)],
          [("Relative closing speed",[("Sum (km/h)",a+b)])],Fraction(d,a+b))
    if (v:=numbers(r"A vehicle travels (\d+) km at (\d+) km/h and returns at (\d+) km/h\. Find average speed in km/h\.")):
        d,a,b=v
        if not min(d,a,b):return None
        t1=Fraction(d,a);t2=Fraction(d,b)
        return result("roundtrip_speed",[("One-way distance",d),("Outward speed",a),("Return speed",b)],
          [("Compute travel times",[("Outward hours",t1),("Return hours",t2)]),("Total distance / total time",[("Distance",2*d),("Time",t1+t2)])],Fraction(2*d,1)/(t1+t2))
    if (v:=numbers(r"Mix (\d+) litres of (\d+)% solution with (\d+) litres of (\d+)% solution\. Find final concentration percentage\.")):
        a,p,b,q2=v
        if not a+b or max(p,q2)>100:return None
        s1=Fraction(a*p,100);s2=Fraction(b*q2,100)
        return result("mixture_conservation",[("A volume",a),("A concentration (%)",p),("B volume",b),("B concentration (%)",q2)],
          [("Conserve solute",[("Solute A",s1),("Solute B",s2)]),("Divide by total mixture",[("Solute",s1+s2),("Total volume",a+b)])],(s1+s2)*100/(a+b))
    if (v:=numbers(r"A (\d+)-litre solution contains (\d+)% salt\. How many litres of pure water must be added to halve the concentration\?")):
        a,p=v
        if not a or not 0<p<=100:return None
        return result("dilution",[("Volume",a),("Salt (%)",p)],[("Solute unchanged; target half concentration",[("Final volume",2*a),("Initial volume",a)])],a)
    if (v:=numbers(r"From (\d+) distinct candidates, how many ways can a chairperson and secretary be selected if roles differ\?")):
        n,=v
        if n<2:return None
        return result("ordered_selection",[("Candidates",n)],[("Choices for distinct roles",[("Chairperson",n),("Secretary",n-1)])],n*(n-1))
    if (v:=numbers(r"Find the mean of the first (\d+) positive even integers\.")):
        n,=v
        if not n:return None
        return result("arithmetic_mean",[("Number of terms",n)],[("Mean of arithmetic sequence is endpoint average",[("First",2),("Last",2*n)])],n+1)
    if (v:=numbers(r"The mean of (\d+) values is (\d+)\. A value (\d+) is removed\. What is the new mean\?")):
        n,m,v0=v
        if n<2:return None
        return result("mean_after_removal",[("Count",n),("Mean",m),("Removed",v0)],
          [("Recover original sum",[("Sum",n*m)]),("Remove value and reduce count",[("New sum",n*m-v0),("New count",n-1)])],Fraction(n*m-v0,n-1))
    return None


def extended_numeric_templates(q):
    """Exact prompt grammars for previously one-frame calculation explanations."""
    prompt=q["question"]
    def numbers(pattern):
        match=re.fullmatch(pattern,prompt)
        if not match:return None
        values=tuple(map(int,match.groups()))
        return values if all(0<=n<=10**9 for n in values) else None
    def result(kind,given,steps,actual):
        check(q,actual)
        return kind,[scene("Given quantities",given)],[scene(caption,cells) for caption,cells in steps]+[scene("Computed answer",[("Result",actual)])]
    def decimal(value):
        # Only finite decimals are supported; no approximate equality to a key.
        from decimal import Decimal, localcontext
        n,d=value.numerator,value.denominator
        remaining=d
        for factor in (2,5):
            while remaining%factor==0:remaining//=factor
        if remaining!=1:raise ModelMismatch("non-terminating decimal")
        with localcontext() as ctx:
            ctx.prec=max(50,len(str(abs(n)))+len(str(d))+10)
            return format(Decimal(n)/Decimal(d),"f")

    if (v:=numbers(r"A price after a (\d+)% increase is Rs (\d+)\. Find the original price\.")):
        p,final=v;factor=Fraction(100+p,100)
        return result("reverse_percentage", [("Increase (%)",p),("Final price (Rs)",final)],
            [("Convert the increase into a multiplier",[("Multiplier",factor)]),
             ("Undo the increase by division",[("Final price",final),("Divide by",factor),("Original",Fraction(final)/factor)])],Fraction(final)/factor)
    if (v:=numbers(r"Evaluate (\d+) × (\d+) \+ (\d+)²\.")):
        a,b,c=v
        return result("operator_precedence",[("Expression",f"{a} × {b} + {c}²")],
            [("Calculate the power first",[("Square",c*c),("Expression",f"{a} × {b} + {c*c}")]),
             ("Multiply before adding",[("Product",a*b),("Expression",f"{a*b} + {c*c}")])],a*b+c*c)
    if (v:=numbers(r"Evaluate (\d+)/(\d+) \+ (\d+)/(\d+) exactly\.")):
        a,b,c,d=v
        if not b or not d:return None
        den=math.lcm(b,d);left=a*(den//b);right=c*(den//d)
        return result("fraction_addition",[("First",f"{a}/{b}"),("Second",f"{c}/{d}")],
            [("Find a common denominator",[("LCM",den)]),
             ("Scale both numerators",[("First",f"{left}/{den}"),("Second",f"{right}/{den}")]),
             ("Add numerators and simplify",[("Unreduced",f"{left+right}/{den}")])],Fraction(left+right,den))
    if (v:=numbers(r"Find simple interest on Rs (\d+) at (\d+)% per annum for (\d+) years\.")):
        principal,rate,years=v;annual=Fraction(principal*rate,100)
        return result("simple_interest",[("Principal (Rs)",principal),("Annual rate (%)",rate),("Years",years)],
            [("Compute interest for one year",[("Principal × rate / 100",annual)]),
             ("Multiply by years; no compounding",[("Annual interest",annual),("Years",years)])],annual*years)
    if (v:=numbers(r"A machine multiplies its input by (\d+) and then adds (\d+)\. If the output is (\d+), what was the input\?")):
        a,b,y=v
        if not a:return None
        x=Fraction(y-b,a)
        return result("inverse_machine",[("First operation",f"Multiply by {a}"),("Second operation",f"Add {b}"),("Output",y)],
            [("Undo the last operation first",[("Subtract",b),("Intermediate",y-b)]),
             ("Undo multiplication",[("Intermediate",y-b),("Divide by",a),("Input",x)]),
             ("Check by running forward",[("Input",x),("After multiplication",x*a),("Output",x*a+b)])],x)
    if (v:=numbers(r"At (\d+) km/h a driver arrives (\d+) minutes late\. At (\d+) km/h the driver arrives (\d+) minutes early, taking the same route and departing at the same time\. What is the route length\?")):
        slow,late,fast,early=v
        if not 0<slow<fast:return None
        dt=Fraction(late+early,60);factor=Fraction(1,slow)-Fraction(1,fast)
        return result("travel_time_difference",[("Slower km/h",slow),("Late minutes",late),("Faster km/h",fast),("Early minutes",early)],
            [("Find the difference in travel time",[("Difference (hours)",dt)]),
             ("Express both times using the same distance d",[("Slow",f"d/{slow}"),("Fast",f"d/{fast}"),("Difference",f"{factor} × d")]),
             ("Solve for distance",[("Time difference",dt),("Divide by",factor)])],dt/factor)
    if (v:=numbers(r"A (\d+) m train travels at (\d+) km/h and overtakes a (\d+) m train travelling at (\d+) km/h in the same direction\. How many seconds elapse from the faster train reaching the slower train’s rear until it completely passes it\?")):
        l1,s1,l2,s2=v
        if s1<=s2:return None
        speed=Fraction(s1-s2)*Fraction(5,18)
        return result("train_overtaking",[("Faster length m",l1),("Faster km/h",s1),("Slower length m",l2),("Slower km/h",s2)],
            [("Relative speed in the same direction",[("Difference km/h",s1-s2),("Difference m/s",speed)]),
             ("The faster train must clear both lengths",[("Distance m",l1+l2)]),
             ("Divide distance by relative speed",[("Distance",l1+l2),("Speed",speed)])],Fraction(l1+l2)/speed)
    if prompt=="A vessel holds 40 L of pure juice. Ten litres are removed and replaced with water, then the mixture is stirred. The same removal and replacement is repeated once. How many litres of original juice remain?":
        volume=40;removed=10;factor=Fraction(volume-removed,volume);first=volume*factor;second=first*factor
        return result("repeated_replacement",[("Vessel volume L",volume),("Replace each time L",removed),("Rounds",2)],
            [("After the first removal and refill",[("Juice L",first),("Water L",volume-first)]),
             ("Stir: only the retained fraction of each ingredient survives",[("Retained fraction",factor),("Juice removed in second round",first*(1-factor))]),
             ("After the second refill",[("Juice L",second),("Water L",volume-second)])],decimal(second)+" L")
    if prompt=="Two fair six-sided dice are rolled independently. What is the probability that at least one shows a 6?":
        outcomes=6*6;none=5*5;p=Fraction(outcomes-none,outcomes)
        return result("dice_complement",[("Dice",2),("Faces per die",6),("Target","At least one 6")],
            [("Count the ordered equally likely outcomes",[("Total",outcomes)]),
             ("Count outcomes with no six on either die",[("Non-six choices per die",5),("Neither six",none)]),
             ("Use the complement",[("Favorable",outcomes-none),("Total",outcomes)])],p)
    if prompt=="A four-person committee is chosen from 5 engineers and 4 designers, all distinct. How many committees contain at least one member from each profession?":
        all_count=math.comb(9,4);engineers=math.comb(5,4);designers=math.comb(4,4)
        return result("committee_complement",[("Engineers",5),("Designers",4),("Committee size",4)],
            [("Choose any four without regard to order",[("All committees",all_count)]),
             ("Exclude committees drawn from a single profession",[("Only engineers",engineers),("Only designers",designers)])],all_count-engineers-designers)
    match=re.fullmatch(r"A quality report shows: Line A produced (\d+) units with (\d+) defects; Line B produced (\d+) with (\d+) defects; Line C produced (\d{1,3}(?:,\d{3})*|\d+) with (\d+) defects\. What percentage of total units were defective\?",prompt)
    v=tuple(int(x.replace(",","")) for x in match.groups()) if match else None
    if v:a,da,b,db,c,dc=v
    if v and prompt.startswith("A quality report shows:"):
        if not a+b+c or da>a or db>b or dc>c:return None
        pct=Fraction((da+db+dc)*100,a+b+c)
        return result("pooled_defect_rate",[("Line A",f"{a} units, {da} defects"),("Line B",f"{b} units, {db} defects"),("Line C",f"{c} units, {dc} defects")],
            [("Pool unit and defect counts",[("Units",a+b+c),("Defects",da+db+dc)]),("Divide total defects by total units and multiply by 100",[("Percent",decimal(pct))])],decimal(pct)+"%")
    match=re.fullmatch(r"A invests Rs (\d+) for (\d+) months; B invests Rs (\d+) after the first (\d+|four) months\. If profit is Rs (\d+), find B’s share\.",prompt)
    if match:
        v=tuple(4 if n=="four" else int(n) for n in match.groups())
        a,months,b,delay,profit=v
        if delay>=months or not a*months+b*(months-delay):return None
        wa=a*months;wb=b*(months-delay)
        return result("capital_time_share",[("A capital",a),("Total months",months),("B capital",b),("B joins after months",delay),("Profit",profit)],
            [("Convert time into capital-month weights",[("A",wa),("B",wb)]),("Allocate profit by weight",[("B fraction",Fraction(wb,wa+wb))])],Fraction(profit*wb,wa+wb))
    if (v:=numbers(r"What is the remainder when (\d+)\^(\d+) is divided by (\d+)\?")):
        base,exponent,modulus=v
        if modulus<2:return None
        acc=1%modulus;power=base%modulus;e=exponent;steps=[]
        while e:
            digit=e&1
            if digit:acc=acc*power%modulus
            steps.append(("Process one binary exponent digit",[("Remaining exponent",e),("Low bit",digit),("Base residue",power),("Accumulated residue",acc)]))
            power=power*power%modulus;e//=2
        return result("modular_exponentiation",[("Base",base),("Exponent",exponent),("Modulus",modulus)],steps,acc)
    if (v:=numbers(r"A student spends (\d+)/(\d+) of a budget on books and (\d+)/(\d+) of the remainder on travel\. What fraction of the original budget remains\?")):
        a,b,c,d=v
        if not b or not d or a>b or c>d:return None
        rem=1-Fraction(a,b);travel=rem*Fraction(c,d)
        return result("fraction_of_remainder",[("Books fraction",Fraction(a,b)),("Travel fraction of remainder",Fraction(c,d))],
            [("Find remaining budget after books",[("Remaining fraction",rem)]),("Travel is a fraction of that remainder, not the original",[("Travel fraction of original",travel)]),("Subtract travel from remainder",[("Before travel",rem),("Travel",travel)])],rem-travel)
    return None


def inferred_letter_step(q):
    match=re.fullmatch(r"Find the next letter \(wrap after Z\): ([A-Z](?:, [A-Z]){2,10}), \?",q["question"])
    if not match:return None
    values=match[1].split(", ");indices=[ord(x)-65 for x in values]
    steps=[(b-a)%26 for a,b in zip(indices,indices[1:])]
    if len(set(steps))!=1:return None
    result=chr((indices[-1]+steps[0])%26+65);check(q,result)
    return "assumed_alphabet_step",[array("Given alphabet sequence",values+["?"])],[
        array("Zero-based alphabet positions",indices),
        array("Observed forward steps modulo 26",steps),
        array("Assuming the fixed step continues",values+[result])]

def networking_calculation(q):
    """Source grammar + independent arithmetic, binary units, and IPv4 intervals."""
    p=q["question"]
    def seq(kind,given,steps):
        return kind,[scene("Given network quantities",given)],[scene(c,pairs,layout) for c,pairs,layout in steps]
    if p=="In a byte-stuffed protocol, escape both 0x7E and 0x7D by inserting 0x7D and XORing that byte with 0x20. Encode payload 11 7E 7D 22 (hex), excluding delimiters.":
        data=[0x11,0x7e,0x7d,0x22];out=[];steps=[]
        for b in data:
            emitted=[0x7d,b^0x20] if b in (0x7e,0x7d) else [b]
            out.extend(emitted)
            steps.append(("Escape reserved byte" if len(emitted)==2 else "Copy ordinary byte",
                          [("Input",f"{b:02X}"),("Emitted"," ".join(f"{x:02X}" for x in emitted)),("Output so far"," ".join(f"{x:02X}" for x in out))],"flow"))
        encoded=" ".join(f"{x:02X}" for x in out)
        check(q,f"{encoded}. 0x7E XOR 0x20 = 0x{0x7e^0x20:02X} and 0x7D XOR 0x20 = 0x{0x7d^0x20:02X}.")
        return seq("byte_stuffing",[("Payload","11 7E 7D 22"),("Escape","7D"),("Reserved","7E, 7D")],steps)
    if p=="A receiver has 128 KiB available for a constant 4 MiB/s input stream while its consumer pauses. How long can it pause from an empty buffer before the buffer becomes full?":
        seconds=Fraction(128,4*1024)
        check(q,f"{float(seconds*1000):g} ms. 128 KiB / 4096 KiB/s = {float(seconds):g} seconds.")
        return seq("buffer_fill_time",[("Capacity","128 KiB"),("Input rate","4 MiB/s")],
            [("Convert the input rate to KiB/s",[("Rate",4*1024)],"relation"),("Divide the capacity by the input rate",[("Time (s)",seconds),("Time (ms)",float(seconds*1000))],"relation")])
    if p=="Two IPv4 subnets 10.12.16.0/20 and 10.12.28.0/22 are assigned to different teams. Are they disjoint? Give the overlap size.":
        import ipaddress
        a=ipaddress.ip_network("10.12.16.0/20");b=ipaddress.ip_network("10.12.28.0/22")
        lo=max(int(a.network_address),int(b.network_address));hi=min(int(a.broadcast_address),int(b.broadcast_address));overlap=max(0,hi-lo+1)
        check(q,f"They overlap by {overlap} addresses. /20 spans third octets 16–31, and /22 spans 28–31, entirely inside the /20.")
        return seq("subnet_intersection",[("First",str(a)),("Second",str(b))],
            [("Convert both CIDR ranges to inclusive endpoints",[("First start",a.network_address),("First end",a.broadcast_address),("Second start",b.network_address),("Second end",b.broadcast_address)],"relation"),
             ("Intersect the address intervals",[("Overlap start",ipaddress.ip_address(lo)),("Overlap end",ipaddress.ip_address(hi)),("Addresses",overlap)],"relation")])
    if p=="A FIFO queue holds 150 packets of exactly 1000 bytes ahead of a newly arriving packet on a 20 Mb/s link. Ignoring a packet already in service, what waiting time is caused by those queued packets?":
        bits=150*1000*8;seconds=Fraction(bits,20_000_000)
        check(q,f"{float(seconds*1000):g} ms. 150 × 1000 × 8 / 20,000,000 = {float(seconds):g} s.")
        return seq("fifo_waiting_time",[("Packets ahead",150),("Bytes per packet",1000),("Link Mb/s",20)],
            [("Convert queued bytes to bits",[("Bits ahead",bits)],"relation"),("Divide by link bit rate",[("Bit/s",20_000_000),("Seconds",seconds),("Milliseconds",float(seconds*1000))],"relation")])
    if p=="A shaper serves a burst of 600 kB at 12 Mb/s. Assume the whole burst is queued initially, no further arrivals and decimal units. How long to drain it?":
        bits=600*1000*8;seconds=Fraction(bits,12_000_000)
        check(q,f"{float(seconds):g} seconds. 600,000 × 8 / 12,000,000 = {float(seconds):g}.")
        return seq("burst_drain_time",[("Burst","600 kB"),("Rate","12 Mb/s")],
            [("Use decimal unit conversion",[("Burst bits",bits),("Bit/s",12_000_000)],"relation"),("Divide bits by bit rate",[("Seconds",float(seconds))],"relation")])
    if p=="A channel has bandwidth 1 MHz and linear signal-to-noise ratio 31. Apply Shannon capacity B log2(1+SNR).":
        factor=1+31;exponent=factor.bit_length()-1
        if 2**exponent!=factor:raise ModelMismatch("not exact logarithm")
        capacity=1_000_000*exponent
        check(q,f"1,000,000×log2(32) = {capacity:,} bit/s = {capacity//1_000_000} Mb/s, the theoretical capacity for the assumed channel model.")
        return seq("shannon_capacity",[("Bandwidth","1 MHz"),("Linear SNR",31)],
            [("Compute 1 + linear SNR",[("1 + SNR",factor),("log2",exponent)],"relation"),("Multiply by bandwidth in Hz",[("Capacity bit/s",capacity),("Capacity Mb/s",capacity//1_000_000)],"relation")])
    return None


def symbolic_complexity(q):
    """Two exact symbolic work-count derivations, not execution traces."""
    p=q["question"]
    if p=="For i=0..n-1, an inner loop runs i times. Derive the exact body count and asymptotic time.":
        check(q,"0+1+...+(n-1)=n(n-1)/2, Theta(n^2).")
        return "triangular_work",[scene("Loop bounds",[("Outer index","0 through n−1"),("Inner count","i")])],[
            array("Illustrative n=5: each outer iteration has a different cost",[0,1,2,3,4]),
            scene("Pair forward and reversed sums",[("Each pair","n−1"),("Number of pairs","n"),("Twice the total","n(n−1)")]),
            scene("Divide by two and retain leading growth",[("Exact count","n(n−1)/2"),("Asymptotic","Θ(n²)")])]
    if p=="An outer index doubles from 1 while i<=n; the inner loop executes i times. Derive total work rather than multiplying worst-case bounds.":
        check(q,"If k=floor(log2 n), work=2^(k+1)-1, between n and 2n for n>=1, hence Theta(n).")
        return "geometric_work",[scene("Loop bounds",[("First index",1),("Next index","2i"),("Stop","i > n")])],[
            array("Illustrative n=10: actual work per outer iteration",[1,2,4,8]),
            scene("Sum the powers of two",[("Last exponent","k = floor(log₂ n)"),("Exact sum","2^(k+1)−1")]),
            scene("Bound the sum for n≥1",[("Lower bound","n"),("Upper bound","< 2n"),("Asymptotic","Θ(n)")])]
    return None

def language_expression(q):
    """Bounded, explicit language examples; not a native compiler trace."""
    p=q["question"]
    def result(kind,given,steps,actual):
        check(q,actual)
        return kind,[scene("Given expression",given)],[scene(c,v,layout) for c,v,layout in steps]
    if m:=re.fullmatch(r"Given int a\[(\d+)\] = \{(\d+(?:, \d+){0,11})\}; what is \*\(a\+(\d+)\)\?",p):
        n,k=int(m[1]),int(m[3]);values=list(map(int,m[2].split(", ")))
        if n!=len(values) or k>=n or any(v>32767 for v in values):return None
        return result("c_array_pointer",[("Array",m[2]),("Offset",k)],
            [("Array elements indexed from zero",[(i,v) for i,v in enumerate(values)],"array"),
             ("Pointer arithmetic advances by elements, not bytes",[("Base element",0),("Offset",k),("Target index",k)],"flow"),
             ("Dereference the selected element",[("Index",k),("Value",values[k])],"relation")],values[k])
    if m:=re.fullmatch(r"What is (\d+)u & (\d+)u\?",p):
        a,b=map(int,m.groups())
        if max(a,b)>65535:return None
        width=max(1,a.bit_length(),b.bit_length());res=a&b
        return result("c_unsigned_and",[("Left operand",a),("Right operand",b)],
            [("Align the binary representations",[("Left",format(a,f"0{width}b")),("Right",format(b,f"0{width}b"))],"relation"),
             ("AND retains positions where both bits are 1",[("Left",format(a,f"0{width}b")),("Right",format(b,f"0{width}b")),("Result",format(res,f"0{width}b"))],"relation"),
             ("Convert binary result to decimal",[("Result",res)],"relation")],res)
    if m:=re.fullmatch(r"How many times does the body execute in for\(int i=(\d+); i>=(\d+); i-=(\d+)\)\?",p):
        start,lower,step=map(int,m.groups())
        if not step or max(start,lower,step)>32767:return None
        count=(start-lower)//step+1 if start>=lower else 0
        if count>78:return None
        steps=[("Check and execute body",[("i",start-i*step),("Completed bodies",i+1)],"timeline") for i in range(count)]
        steps.append(("Condition becomes false",[("Next i",start-count*step),("Lower bound",lower),("Body count",count)],"relation"))
        return result("c_descending_loop",[("Start",start),("Lower bound",lower),("Decrement",step)],steps,count)
    if m:=re.fullmatch(r"Given int rem\(int a,int b\) \{return a%b;\} what is rem\((\d+),(\d+)\)\?",p):
        a,b=map(int,m.groups())
        if not b or max(a,b)>32767:return None
        quotient,remainder=divmod(a,b)
        return result("c_remainder",[("Argument a",a),("Argument b",b)],
            [("Bind the call arguments",[("a",a),("b",b)],"relation"),
             ("Integer quotient and remainder",[("Quotient",quotient),("a − quotient × b",remainder)],"relation"),
             ("Return the remainder",[("Return value",remainder)],"flow")],remainder)
    if m:=re.fullmatch(r"What is printed by `int a=(\d+), b=(\d+); std::cout << a / b;`\?",p):
        a,b=map(int,m.groups())
        if not b or max(a,b)>32767:return None
        quotient,remainder=divmod(a,b)
        return result("cpp_integer_division",[("int a",a),("int b",b)],
            [("Both operands are integers",[("Quotient",quotient),("Remainder",remainder)],"relation"),
             ("Integer division discards fractional part; stream prints the integer",[("Output",quotient)],"flow")],quotient)
    if p=="What hexadecimal string results from packing this integer in big-endian byte order?" and q.get("code")=="import struct\nprint(struct.pack('>H', 258).hex())":
        # Match actual source text, not a guessed integer or answer.
        value=258;octets=value.to_bytes(2,"big")
        return result("python_big_endian",[("Format",">H"),("Integer",value)],
            [("Split the unsigned 16-bit value into bytes",[("High byte",f"{octets[0]:02x}"),("Low byte",f"{octets[1]:02x}")],"array"),
             ("Big endian stores the high byte first",[(i+1,f"{b:02x}") for i,b in enumerate(octets)],"array"),
             ("Hex encodes two digits per byte",[("Output",octets.hex())],"flow")],octets.hex())
    return None

def verbal_evidence(q):
    """Extract the unique literal next-action option from the given final sentence."""
    prompt=q["question"]
    if not prompt.endswith("\nWhat action is planned next?"):return None
    passage=prompt.removesuffix("\nWhat action is planned next?")
    sentences=passage.split(". ")
    if len(sentences)<2:return None
    final=sentences[-1]
    options=q.get("options")
    if not isinstance(options,dict):return None
    # Match word boundaries to avoid substring coincidences; fail closed on
    # paraphrases, nonunique literal matches, or source disagreement.
    matches=[(k,v) for k,v in options.items() if isinstance(k,str) and isinstance(v,str)
             and re.search(r"(?<!\w)"+re.escape(v)+r"(?!\w)",final,re.I)]
    if len(matches)!=1:return None
    key,phrase=matches[0]
    if q.get("answer")!=key or q.get("answer_text")!=phrase:raise ModelMismatch("literal evidence disagrees with source option")
    return "literal_next_action_evidence",[scene("Read the passage and identify the planned action",[("Question","What action is planned next?")])],[
        scene("Find the sentence about future action",[("Evidence",final)],"passage"),
        scene("Compare the exact action with the options",[("Evidence phrase",phrase),("Matching option",key)],"relation")]


def database_state(q):
    """Small relational rules with explicit, independently computed examples."""
    p=q["question"]
    def result(kind,given,steps,answer):
        check(q,answer)
        return kind,[scene("Given database conditions",given)],[scene(c,v) for c,v in steps]
    if p=="Two-pass Grace hash join R=100,S=200 pages; partitions fit memory, no recursive partitioning, ignore output. Calculate I/O.":
        pages=100+200;total=3*pages
        return result("grace_hash_join_io",[("R pages",100),("S pages",200),("Output writes","Excluded")],
            [("Read both input relations",[("Read",pages),("Total",pages)]),("Write partitions",[("Write",pages),("Total",2*pages)]),("Read partitions to join",[("Read",pages),("Total I/Os",total)])],
            f"3×(100+200)={total} I/Os: {pages} input reads, {pages} partition writes, {pages} partition reads.")
    if p=="R(A,B,C), F={A→B,B→C,C→A}. Find every candidate key.":
        deps=[("A","B"),("B","C"),("C","A")];steps=[];keys=[]
        for start in "ABC":
            closure={start}
            while True:
                next_set=closure|{b for a,b in deps if a in closure}
                if next_set==closure:break
                closure=next_set
                steps.append((f"Expand {start} closure",[("Closure","".join(sorted(closure)))]))
            if closure==set("ABC"):keys.append(start)
        if keys!=list("ABC"):raise ModelMismatch("candidate key calculation")
        return result("cyclic_fd_closure",[("Attributes","A, B, C"),("Dependencies","A → B, B → C, C → A")],
            steps+[("Each singleton reaches every attribute",[("Minimal keys",", ".join(keys))])],
            "A, B and C each have closure ABC, so the three singletons are the candidate keys.")
    if p=="In {AB→C,C→D,AB→D}, identify a redundant FD.":
        closure=set("AB")
        for lhs,rhs in [(set("AB"),"C"),(set("C"),"D")]:
            if lhs<=closure:closure.add(rhs)
        if "D" not in closure:raise ModelMismatch("redundancy calculation")
        return result("fd_redundancy",[("Dependencies","AB → C, C → D, AB → D")],
            [("Test without the suspected redundant dependency",[("Start closure","AB")]),("Apply AB → C",[("Closure","ABC")]),("Apply C → D",[("Closure","".join(sorted(closure))),("Redundant","AB → D")])],
            "AB→D is redundant because AB→C and C→D imply it.")
    if p=="EMPLOYEE(EID,DepartmentID,DepartmentName) has EID → DepartmentID and DepartmentID → DepartmentName. Infer the transitive dependency.":
        return result("fd_transitivity",[("First FD","EID → DepartmentID"),("Second FD","DepartmentID → DepartmentName")],
            [("Follow employee identifier to department",[("Determines","DepartmentID")]),("Follow department identifier to name",[("Determines","DepartmentName")]),("Combine dependencies",[("Transitive FD","EID → DepartmentName")])],
            "EID → DepartmentName follows by transitivity.")
    if p=="Departments 10 and 20 exist. Classify employee references 10, 30 and NULL when department FK is nullable.":
        refs=[10,30,None];valid=[v is None or v in {10,20} for v in refs]
        if valid!=[True,False,True]:raise ModelMismatch("nullable foreign key calculation")
        return result("nullable_fk_check",[("Department keys","10, 20"),("Employee refs","10, 30, NULL"),("Nullable","Yes")],
            [("Match each non-null reference",[("10","Exists"),("30","Missing")]),("Nullable FK permits NULL",[("NULL","Valid; no referenced key required")]),("Reference check",[("10","Valid"),("30","Invalid"),("NULL","Valid")])],
            "10 valid, 30 invalid, NULL valid under ordinary nullable single-column foreign key semantics.")
    return None


def relational_algebra(q,datasets):
    """Evaluate only explicitly supported RA expressions on the source-owned table."""
    variants={
        "Using dataset RA, select CSE students and evaluate the expression.":"selection",
        "Using RA, project Branch from STUDENT. Give the result under set semantics.":"projection",
        "Using RA, return names of CSE students using relational algebra.":"selection_projection",
    }
    kind=variants.get(q["question"])
    if not kind or q.get("dataset_ids")!=["RA"]:return None
    table=datasets.get("RA",{}).get("tables",{}).get("STUDENT",{})
    rows=table.get("rows")
    if table.get("columns")!=["SID","Name","Branch"] or not isinstance(rows,list) or not 1<=len(rows)<=12:
        return None
    if any(not isinstance(r,list) or len(r)!=3 or type(r[0]) is not int or
           any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z]{1,24}",v) for v in r[1:]) for r in rows):
        return None
    if len({r[0] for r in rows})!=len(rows):return None
    def row_cells(values):return [(i+1,", ".join(map(str,r))) for i,r in enumerate(values)]
    neutral=[scene("STUDENT relation from dataset RA",[("Columns","SID, Name, Branch")]+row_cells(rows),"array")]
    steps=[]
    filtered=[r for r in rows if r[2]=="CSE"]
    if kind!="projection":
        steps.append(scene("Evaluate Branch = CSE for each tuple",[(str(r[0]),"keep" if r[2]=="CSE" else "discard") for r in rows],"array"))
        steps.append(scene("Retain selected tuples",row_cells(filtered) or [("Rows","None")],"array"))
    if kind=="selection":
        actual="σ[Branch='CSE'](STUDENT) returns "+", ".join("("+",".join(map(str,r))+")" for r in filtered)+"."
    elif kind=="projection":
        values=[r[2] for r in rows];distinct=list(dict.fromkeys(values))
        steps.extend([array("Project the Branch column",values),array("Set semantics remove duplicate values",distinct)])
        actual="π[Branch](STUDENT) = {"+",".join("("+v+")" for v in distinct)+"}."
    else:
        distinct=list(dict.fromkeys(r[1] for r in filtered))
        steps.append(scene("Project Name; remove duplicates",[(i+1,v) for i,v in enumerate(distinct)] or [("Names","None")],"array"))
        actual="π[Name](σ[Branch='CSE'](STUDENT)) = {"+", ".join(distinct)+"}."
    check(q,actual)
    return "relational_"+kind,neutral,steps


def java_dispatch(q):
    # Use only student-visible declarations; never consult hidden harness support.
    if q["question"]!="Predict the exact output: inherited class method versus default (Java 21)." or q.get("code")!="System.out.print(new B().name());":return None
    m=re.fullmatch(r'interface I \{ default String name\(\)\{return "([A-Za-z]+)";\} \} static class A \{public String name\(\)\{return "([A-Za-z]+)";\}\} static class B extends A implements I \{\}',q.get("question_declarations",""))
    if not m:return None
    interface,base=m.groups()
    check(q,base)
    return "java_class_method_precedence",[scene("Given method declarations",[
        ("Interface I",f'name() returns "{interface}"'),("Class A",f'name() returns "{base}"'),("Class B","extends A, implements I")])],[
        scene("Inspect B for its own name() declaration",[("B","No override")]),
        scene("Resolve inherited concrete superclass method",[("A.name()",f'returns "{base}"'),("I.name()","Default fallback")]),
        scene("Class method wins over interface default",[("Printed output",base)],"flow")]

RECIPES=(positions,direction,ranking,letter,encoding,series,clock,calendar,percentage,numeric_templates,extended_numeric_templates,inferred_letter_step,networking_calculation,symbolic_complexity,language_expression,verbal_evidence,database_state,java_dispatch)

def model(q,datasets=None):
    if not isinstance(q.get("question"),str) or len(q["question"])>4000:return None
    if isinstance(datasets,dict):
        result=relational_algebra(q,datasets)
        if result:return result
    for recipe in RECIPES:
        result=recipe(q)
        if result:return result
    return None
