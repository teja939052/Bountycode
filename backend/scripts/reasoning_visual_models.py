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


RECIPES=(positions,direction,ranking,letter,encoding,series,clock,calendar,percentage,numeric_templates)

def model(q):
    if not isinstance(q.get("question"),str) or len(q["question"])>4000:return None
    for recipe in RECIPES:
        result=recipe(q)
        if result:return result
    return None
