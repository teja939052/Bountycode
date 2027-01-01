"""B001 deterministic public formative drafts. No canonical bank or release writes.
Run against B001_lessons.jsonl in this directory. Emits 500 draft instances,
explicitly grouped into 20 unreviewed source families; not independent supply.
"""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
import hashlib, json, random, sys
from collections import Counter
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
lessons={r['design_ref']:r for r in map(json.loads,(root/'B001_lessons.jsonl').read_text(encoding='utf-8').splitlines())}
rng=random.Random(20270101)
out=[]; seen=set()
def emit(ref, prompt, answer, explanation, state, draft_model):
    assert prompt not in seen, prompt
    seen.add(prompt)
    obj=lessons[ref]; digest=hashlib.sha256(prompt.encode()).hexdigest()
    out.append(dict(draft_id='draft.B001.variant.'+ref+'.'+digest[:12],design_ref=ref,
        design_row_sha256=obj['design_row_sha256'],lesson_draft_ref=obj['draft_id'],
        source_family_candidate='B001.'+ref, role='FORMATIVE_VARIANT_DRAFT_ONLY',
        prompt=prompt,draft_reference_answer=str(answer),worked_explanation=explanation,
        progressive_hint_drafts=[obj['discriminating_probe'],obj['repair_mission']],
        visual_spec={'proposed_semantic_model':draft_model,'input_state':state,'choreography':obj['visual_choreography'],'renderer_verified':False},
        generation_evidence='DETERMINISTIC_REFERENCE_CHECKED_IN_GENERATOR',
        family_review='PENDING_NEAR_DUPLICATE_AND_HUMAN_REVIEW',release_eligible=False))
def refq(n): return 'G3.1-L'+str(1146+n)
def refr(n): return 'H3.3-L'+str(2030+n)
# All variants within a single family intentionally share skills and must not be
# distributed into independent/retest pools. The counter is not a content claim.
for n in range(40):
    # Distinct difficulty and operation choices; deterministic uniqueness via n.
    x=-(100+3*n); y=x-rng.randint(1,10); z=(n+1)*7
    values=[D(x)/100,D(y)/100,D(z)/100]; shuffled=rng.sample(values,3)
    ans=sorted(values); assert ans==[D(y)/100,D(x)/100,D(z)/100]
    emit(refq(0),f"Order {', '.join(map(str,shuffled))} from smallest to largest.",', '.join(map(str,ans)),
         'Align hundredths; compare signed integer numerators before dividing by 100.',
         {'values':list(map(str,shuffled)),'ordered':list(map(str,ans))},'signedDecimalOrder')
    a=-(n+3); b=rng.randint(4,24); c=rng.randint(2,12); total=a+b-c
    assert sum([a,b,-c])==total
    emit(refq(1),f"A balance starts at {a}, receives {b}, then pays {c}. Final signed balance?",total,
         f"{a}+{b}-{c}={total}. Move right for credit and left for debit.",
         {'start':a,'changes':[b,-c],'end':total},'signedNumberLine')
    count=29+5*n; size=3+n%9; q,r=divmod(count,size); assert size*q+r==count and 0<=r<size
    emit(refq(2),f"Pack {count} items into cartons of {size}. Give full cartons and remaining items.",f"{q}, {r}",
         f"{count} = {size} × {q} + {r}; fewer than {size} remain.",
         {'total':count,'group_size':size,'quotient':q,'remainder':r},'groupedArray')
    a=20+n; b=2+n%4; c=3+n%5; d=2+n%3; val=a-b*(c+d)
    assert val==a-b*c-b*d
    emit(refq(3),f"Evaluate {a} - {b} × ({c} + {d}).",val,
         f"Brackets yield {c+d}, product {b*(c+d)}, then subtract from {a}.",
         {'expression':f"{a}-{b}*({c}+{d})",'steps':[c+d,b*(c+d),val]},'expressionTree')
    a=n+1; b=n+4; c=1+n%3; d=n+7; op='+' if n%2==0 else '-'
    val=F(a,b)+F(c,d) if op=='+' else F(a,b)-F(c,d)
    assert val==F(a*d+(c*b if op=='+' else -c*b),b*d)
    emit(refq(4),f"Compute {a}/{b} {op} {c}/{d} in reduced fractional form.",val,
         f"Use a common denominator {b*d}; combine numerators then reduce to {val}.",
         {'fractions':[[a,b],[c,d]],'operator':op,'answer':str(val)},'fractionStrips')
    a=n+1;b=n+3;c=2+n%5;d=c+3
    val=F(a,b)*F(c,d); assert val==F(a*c,b*d)
    emit(refq(5),f"A plot of {a}/{b} hectares has {c}/{d} of it planted. Find planted area as a fraction of a hectare.",val,
         f"Multiply fractions: {a*c}/{b*d}; reduce to {val}.",
         {'factors':[[a,b],[c,d]],'answer':str(val)},'fractionArea')
    a=n+2;b=n+5;c=1+n%4;d=c+4
    val=F(a,b)/F(c,d); assert val*F(c,d)==F(a,b)
    emit(refq(6),f"How many portions of size {c}/{d} L equal {a}/{b} L? Give exact fractional number of portions, not rounded.",val,
         f"Multiply {a}/{b} by reciprocal {d}/{c}; result {val}.",
         {'total':[a,b],'portion':[c,d],'count':str(val)},'fractionPortions')
    whole=n+1; den=3+n%7; num=1+n%(den-1); val=F(whole*den+num,den)
    assert val==whole+F(num,den)
    emit(refq(7),f"Convert {whole} {num}/{den} to a reduced improper fraction.",val,
         f"{whole} wholes give {whole*den} denominator-sized parts, plus {num}; reduce if needed.",
         {'whole':whole,'numerator':num,'denominator':den,'answer':str(val)},'mixedFraction')
    a=100+7*n;b=11+n%19; res=a+b
    assert (D(a)/100+D(b)/100)*100==res
    emit(refq(8),f"A plank measures {D(a)/100} metres and a second measures {b} centimetres. Combined length in centimetres?",res,
         f"First plank is {a} cm; add {b} cm to get {res} cm.",
         {'metres':str(D(a)/100),'centimetres':b,'total_cm':res},'unitScale')
    block=10+n; val=F(block,99); assert val*99==block
    emit(refq(9),f"Convert the decimal 0.{block}{block}{block}… (the two-digit block {block} repeats forever) to a reduced fraction.",val,
         f"Let x repeat; 100x-x={block}; x={block}/99={val}.",
         {'repeating_block':str(block),'multiplier':100,'answer':str(val)},'repeatingDecimal')
# Reasoning: explicit rules avoid ambiguous next-term tasks.
analogy=[('thermometer','temperature','ruler','length'),('clock','time','scale','mass'),
 ('barometer','pressure','speedometer','speed'),('compass','direction','odometer','distance travelled'),
 ('hygrometer','humidity','voltmeter','voltage'),('ammeter','electric current','anemometer','wind speed'),
 ('seismometer','ground motion','rain gauge','rainfall'),('calorimeter','heat transfer','pedometer','step count'),
 ('tape measure','length','stopwatch','elapsed time'),('protractor','angle','tachometer','rotational speed')]
for n in range(10):
    a=3+n*4; step=2+n; seq=[a+step*i for i in range(4)]; nxt=a+4*step
    assert all(y-x==step for x,y in zip(seq,seq[1:])) and nxt-seq[-1]==step
    emit(refr(0),f"With constant difference, continue {seq}.",nxt,
         f"Each difference is {step}; add it once more.",{'sequence':seq,'difference':step,'next':nxt},'differenceTrack')
    a=n+2; k=2+n%3; seq=[a*k**i for i in range(4)]; nxt=a*k**4
    assert all(y==k*x for x,y in zip(seq,seq[1:])) and nxt==seq[-1]*k
    emit(refr(1),f"With a constant multiplier, continue {seq}.",nxt,
         f"Each term is multiplied by {k}.",{'sequence':seq,'multiplier':k,'next':nxt},'ratioTrack')
    a=n+2;b=30+2*n; d=2+n%3;e=1+n%4; seq=[x for j in range(3) for x in (a+j*d,b-j*e)]; nxt=a+3*d
    assert seq[::2]+[nxt]==[a+j*d for j in range(4)]
    emit(refr(2),f"Odd positions increase by {d}; even positions decrease by {e}. Continue {seq}.",nxt,
         f"The next position is odd; advance {seq[-2]} by {d}.",{'odd':seq[::2],'even':seq[1::2],'next':nxt},'interleavedTrack')
    a=n+4; b=n+1;c=2; seq=[a+b*j+c*j*(j-1)//2 for j in range(4)]; nxt=a+4*b+6*c
    assert nxt-seq[-1]==(seq[-1]-seq[-2])+c
    emit(refr(3),f"With constant second difference {c}, continue {seq}.",nxt,
         f"The last difference is {seq[-1]-seq[-2]}; the next adds {c}.",{'sequence':seq,'second_difference':c,'next':nxt},'differenceTriangle')
    exp=2+n%2; start=n+1; seq=[i**exp for i in range(start,start+4)]; nxt=(start+4)**exp
    assert nxt==pow(start+4,exp)
    emit(refr(4),f"Consecutive integer powers with exponent {exp}, starting at base {start}: {seq}. Next?",nxt,
         f"Next base {start+4}, raise to {exp}.",{'base_start':start,'power':exp,'sequence':seq,'next':nxt},'powerGrid')
    a=10+n; d=3+n%4; idx=1+n%3; seq=[a+j*d for j in range(5)]; expected=seq[idx];seq[idx]+=1
    assert [j for j,x in enumerate(seq) if x!=a+j*d]==[idx]
    emit(refr(5),f"Rule: start {a}, add {d} per step. Exactly one term in {seq} is corrupted. State its 1-based position and correct value.",f"{idx+1}, {expected}",
         f"Expected term at position {idx+1}: {a}+{idx}×{d}={expected}.",{'sequence':seq,'wrong_index':idx,'correct':expected},'expectedObserved')
    start=(20+n)%26; shift=(n+3)*(-1 if n%2 else 1); letter=chr(65+start); dest=chr(65+(start+shift)%26)
    assert (ord(dest)-ord(letter)-shift)%26==0
    emit(refr(6),f"On the cyclic A–Z alphabet, shift {letter} by {shift:+d} positions (positive forward). Result?",dest,
         f"Use zero-based index {start}; wrap modulo 26.",{'start':letter,'shift':shift,'result':dest},'alphabetRing')
    start=n; steps=[2,3,4]; idxs=[start]
    for s in steps: idxs.append((idxs[-1]+s)%26)
    seq=[chr(65+x) for x in idxs]; dest=chr(65+(idxs[-1]+5)%26)
    assert (ord(dest)-ord(seq[-1]))%26==5
    emit(refr(7),f"Letters move cyclically by +2,+3,+4,+5. Continue {' '.join(seq)}.",dest,
         f"Next jump +5 from {seq[-1]}, wrapping if needed.",{'letters':seq,'steps':[2,3,4,5],'next':dest},'letterSteps')
    start=12+n; d=-1; number=20+n; delta=2+n%3; seq=[chr(65+(start+j*d)%26)+str(number+j*delta) for j in range(3)]; dest=chr(65+(start+3*d)%26)+str(number+3*delta)
    assert int(dest[1:])==number+3*delta
    emit(refr(8),f"Letters move back one cyclic position; numbers increase by {delta}. Continue {', '.join(seq)}.",dest,
         f"Move one letter back and add {delta} to the final number.",{'sequence':seq,'letter_delta':d,'number_delta':delta,'next':dest},'dualTrack')
    a,b,c,d=analogy[n]
    assert len({a,b,c,d})==4
    emit(refr(9),f"Use only the relation 'instrument measures quantity': {a} : {b} :: {c} : ?",d,
         f"The shared relation is measurement, not appearance; {c} measures {d}.",
         {'known_instrument':a,'known_quantity':b,'target_instrument':c,'target_quantity':d},'semanticRelation')
    out[-1]['generation_evidence']='AUTHORED_RELATION_TABLE_REVIEW_REQUIRED'
assert len(out)==500 and len({x['draft_id'] for x in out})==500
assert len(Counter(x['source_family_candidate'] for x in out))==20
path=root/'B001_formative_variants.jsonl'
path.write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in out),encoding='utf-8')
print(f'{len(out)} unique prompts; {len(Counter(x["source_family_candidate"] for x in out))} proposed formative families; 490 deterministic checks, 10 authored analogy relation checks; no independent eligibility.')
