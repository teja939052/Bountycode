"""Reference capability: exact percentage transformations, generated probes and trace-based tutoring.
Pure functions; no database, network, LLM or production authority.
"""
from fractions import Fraction as F
from random import Random
from decimal import Decimal, InvalidOperation, localcontext

def number(x):
    if isinstance(x,bool): raise ValueError('Expected a number')
    try:
        d=Decimal(str(x))
        if not d.is_finite() or abs(d)>4000000 or d.as_tuple().exponent < -22: raise ValueError('Number outside supported range')
        return F(d)
    except (InvalidOperation,TypeError): raise ValueError('Expected a number')

def display(x):
    if x.denominator==1: return str(x.numerator)
    with localcontext() as ctx:
        ctx.prec=50
        return format(Decimal(x.numerator)/Decimal(x.denominator),'f').rstrip('0').rstrip('.')

def scenario(base=1000, up=20, down=20):
    b,u,d=map(number,(base,up,down))
    if any((v*1000000).denominator!=1 for v in (b,u,d)): raise ValueError('Scenario precision limited to six decimal places')
    if not 1<=b<=1000000 or not 0<=u<=100 or not 0<=d<=100: raise ValueError('Invalid scenario')
    return {'base':display(b),'rates':[display(u),display(-d)]}

def trace(s):
    b=number(s['base']); out=[b]
    for r in s['rates']: out.append(out[-1]*(1+number(r)/100))
    return out

def scene(s,step):
    t=trace(s); step=max(0,min(2,int(step)))
    return {'nodes':[{'id':f'amount-{i}','label':['Original','After increase','After decrease'][i],'value':display(v),'scale':float(v/max(t[:step+1]))} for i,v in enumerate(t[:step+1])], 'edges':[{'from':i-1,'to':i,'rate':s['rates'][i-1],'base':display(t[i-1]),'delta':display(t[i]-t[i-1])} for i in range(1,step+1)]}

def predictions(s):
    b=number(s['base']); u,d=map(number,s['rates']); t=trace(s)
    return {'correct':t[-1], 'original_base':b*(1+(u+d)/100), 'ignore_second':t[1], 'reverse_sign':t[1]*(1-d/100)}

def diagnose(s,answer):
    a=number(answer); p=predictions(s)
    if a==p['correct']: return {'correct':True,'candidates':[]}
    return {'correct':False,'candidates':[k for k,v in p.items() if k!='correct' and v==a] or ['unclassified']}

def variant(seed,kind='probe'):
    r=Random(seed); b=r.choice([400,500,800,1000,1200,2000]); u=r.choice([10,20,25,40,50]); d=r.choice([10,20,25,40,50]);
    if kind=='transfer': d=u
    return scenario(b,u,d)

def probe(s):
    # Equal bases cannot discriminate the two hypotheses.
    t = trace(s)
    if t[0] == t[1]:
        return {'prompt': 'The original and current amounts are equal here, so this choice cannot distinguish which base you used.',
                'options': [display(t[0])]}
    return {'prompt': 'After the first change, which amount should the second percentage use as its base?',
            'options': [display(t[0]), display(t[1])]}

def evaluate_probe(s,answer,candidates):
    a=number(answer); t=trace(s)
    if t[0] == t[1]: return 'uncertain'
    if a==t[0] and 'original_base' in candidates: return 'supported_original_base'
    if a==t[1]: return 'base_understood_check_arithmetic'
    return 'uncertain'

def hint(s,level,answer=None):
    t=trace(s); rate=number(s['rates'][1]); b=t[0]
    candidates=diagnose(s,answer)['candidates'] if answer is not None else []
    if level==1:
        if 'original_base' in candidates: return f'You may be using the original {display(b)} twice. Which amount exists immediately before the second change?'
        if 'ignore_second' in candidates: return 'Your result matches the first change. What operation remains?'
        if 'reverse_sign' in candidates: return 'Check whether the second change increases or decreases the current amount.'
        return 'Track the amount after each operation. Which amount is the base for the next percentage?'
    if level==2:
        if t[1] == b:
            return f'The first change leaves the amount at {display(b)}, so the original and current bases are equal. Find {display(abs(rate))}% of the current amount.'
        return f'The second operation acts on {display(t[1])}, not {display(b)}. Find {display(abs(rate))}% of that amount.'
    if level==3: return f'Compute {display(t[1])} × {display(1+rate/100)}. This is the multiplier for the second change.'
    raise ValueError('Hint level must be 1–3')

def tutor(s,question,step,answer=None):
    """Bounded contextual tools, not a general conversational AI."""
    q=question.lower(); t=trace(s)
    if 'why' in q or 'base' in q: return hint(s,1,answer) if step<1 else f'The first operation changes {display(t[0])} into {display(t[1])}. The second operation uses that new amount.'
    if 'formula' in q or 'shortcut' in q: return 'Multiply the current amount by (1 + signed rate / 100) for each change. Negative rates represent decreases.'
    if 'hint' in q or 'stuck' in q: return hint(s,1,answer)
    return 'This local tutor supports questions about the changing base, the multiplier, or a hint. Open-ended tutoring requires the production AI adapter.'
