"""Bounded, deterministic teaching models. Integer inputs and explicit units.
SQL is executed against an isolated SQLite fixture using fixed queries only.
No arbitrary code, user SQL, AI calls, or production evidence writes.
"""
from copy import deepcopy
from random import Random
from math import comb, gcd
import sqlite3
from contextlib import closing
from . import expansion

# title, learning objective, domain, named input fields (label, min, max)
SPECS={
 'ratio':('Ratio allocation','Divide a total into proportional shares','aptitude.ratio',[('First ratio',1,12),('Second ratio',1,12),('Value per part',1,100)]),
 'average':('Weighted average','Weight group means by group size','aptitude.average',[('Group A size',1,10),('Group B size',1,10),('Group A mean',1,30),('Group B mean',1,30)]),
 'profit':('Profit and loss','Use cost price as the percentage base','aptitude.profit_loss',[('Cost in hundreds of rupees',1,20),('Profit percent',1,80)]),
 'interest':('Simple interest','Accumulate interest on the original principal','aptitude.interest',[('Principal in hundreds of rupees',1,50),('Annual rate (%)',1,20),('Years',1,8)]),
 'compound':('Compound interest','Reinvest interest into the next period','aptitude.interest',[('Principal in hundreds of rupees',1,20),('Annual rate (%)',1,20),('Years',1,3)]),
 'work_rate':('Combined work','Add work rates rather than completion times','aptitude.time_work',[('A days alone',1,20),('B days alone',1,20)]),
 'speed':('Relative speed','Add speeds for opposite directions','aptitude.speed_distance',[('A speed km/h',1,100),('B speed km/h',1,100),('Hours',1,5)]),
 'mixture':('Mixtures','Track solute and total volume separately','aptitude.mixture',[('A litres',1,20),('A concentration (%)',0,100),('B litres',1,20),('B concentration (%)',0,100)]),
 'combinations':('Combinations','Count unordered selections without repetition','aptitude.combinatorics',[('Available objects',2,12),('Selection size',0,2)]),
 'probability':('Probability','Count favourable and total equally likely outcomes','aptitude.probability',[('Red balls',1,12),('Blue balls',1,12)]),
 'data_interpretation':('Data interpretation','Compare category totals and changes','aptitude.data_interpretation',[('January sales',1,100),('February sales',1,100),('March sales',1,100)]),
 'number_series':('Arithmetic series','Identify a constant difference','reasoning.series',[('First term',-20,20),('Difference',-10,10),('Number of terms',3,8)]),
 'directions':('Direction tracking','Resolve displacement into horizontal and vertical axes','reasoning.directions',[('East steps',1,20),('North steps',1,20),('West steps',1,20)]),
 'ranking':('Ranking','Convert ranks from opposite ends','reasoning.ranking',[('People ahead',0,20),('People behind',0,20)]),
 'syllogism':('Syllogism counterexamples','Test whether a conclusion follows in all models','reasoning.syllogism',[('A member index',0,2),('B member mask',0,7),('C member mask',0,7)]),
 'boolean_logic':('Boolean logic','Distinguish AND, OR and negation','ct.boolean',[('A (0 or 1)',0,1),('B (0 or 1)',0,1),('Operator: 0 AND, 1 OR, 2 XOR',0,2)]),
 'pseudo_nested':('Nested loops','Count iterations from explicit bounds','pseudocode.loops',[('Outer iterations',1,8),('Inner iterations',1,8),('Increment',1,5)]),
 'pseudo_branch':('Branch tracing','Execute exactly one branch of an if/else','pseudocode.conditions',[('Input x',-10,10),('Threshold',-5,5),('Adjustment',1,10)]),
 'sql_filter':('SQL filtering','Evaluate WHERE before projection','sql.select',[('Minimum salary',1,10),('Department (1 or 2)',1,2),('Salary offset',0,5)]),
 'sql_join':('SQL joins','Observe one-to-many join multiplicity','sql.joins',[('Orders for A',0,5),('Orders for B',0,5),('Join: 0 inner, 1 left',0,1)]),
 'sql_group':('SQL grouping','Aggregate groups and apply HAVING','sql.group_by',[('Minimum group total',1,20),('A quantity',1,10),('B quantity',1,10)]),
 'sql_null':('SQL NULL','Distinguish COUNT(*) from COUNT(column)','sql.null',[('Known values',1,5),('NULL values',1,5),('Count: 0 all, 1 non-null',0,1)]),
 'db_keys':('Candidate key uniqueness','Test duplicate composite keys','dbms.keys',[('First ID',1,5),('Second ID',1,5),('First term',1,3),('Second term',1,3)]),
 'os_fcfs':('FCFS scheduling','Compute waiting time on a nonpreemptive CPU','os.scheduling',[('P1 burst',1,10),('P2 burst',1,10),('P3 burst',1,10)]),
 'os_rr':('Round robin','Rotate ready processes using a time quantum','os.scheduling',[('P1 burst',1,8),('P2 burst',1,8),('P3 burst',1,8),('Quantum',1,5)]),
 'os_fifo':('FIFO page replacement','Evict the earliest loaded page on a fault','os.memory',[('Frames',1,4),('First page',1,4),('Second page',1,4),('Third page',1,4)]),
 'cn_subnet':('IPv4 subnet capacity','Separate network and host bits','cn.subnetting',[('Prefix length',24,30)]),
 'cn_latency':('Transmission delay','Separate serialization time from propagation','cn.networking',[('Packet size (kilobits)',1,100),('Link rate (kilobits/ms)',1,10),('Propagation delay (ms)',1,20)]),
 'c_integer':('C integer division','Truncate nonnegative integer division','c.operators',[('Dividend',0,100),('Divisor',1,10)]),
 'cpp_overload':('C++ overload selection','Select an exact-match overload in a bounded example','cpp.functions',[('Argument type: 0 int, 1 double',0,1),('Integer return',1,20),('Double return',21,40)]),
 'python_slice':('Python slicing','Use inclusive start and exclusive stop','python.sequences',[('Start',0,3),('Stop',4,7),('Step',1,3)]),
 'java_dispatch':('Java virtual dispatch','Choose overridden instance method by runtime type','java.oop',[('Object: 0 Base, 1 Child',0,1),('Base return',1,20),('Child return',21,40)]),
 'verbal_agreement':('Subject–verb agreement','Find the subject head despite an intervening phrase','verbal.grammar',[('Subject number: 0 singular, 1 plural',0,1),('Nearby noun number: 0 singular, 1 plural',0,1),('Sentence context',0,3)]),
 'git_ancestry':('Git ancestry','Distinguish fast-forward from divergent histories','git.branches',[('Shared commits',1,5),('Main-only commits',0,5),('Feature-only commits',1,5)]),
  'testing_boundary':('Boundary testing','Find an off-by-one range defect','se.testing',[('Minimum',0,10),('Range width',1,10),('Input offset',-1,11)]),
}
SPECS.update(expansion.SPECS)
from . import deep_experiments
SPECS.update(deep_experiments.SPECS)
META={k:v[:3] for k,v in SPECS.items()}

def validate(f,p):
    if not isinstance(p,list) or len(p)!=len(SPECS[f][3]):raise ValueError('Incorrect number of input values')
    for v,(name,lo,hi) in zip(p,SPECS[f][3]):
        if type(v) is not int or not lo<=v<=hi:raise ValueError(f'{name}: expected integer {lo}–{hi}')
    return p[:]

def model(f,p):
    p=validate(f,p)
    if f in expansion.SPECS:return expansion.model(f,p)
    if f in deep_experiments.SPECS:return deep_experiments.model(f,p)
    frames=[]; h={}; unit='integer'
    def emit(message,headers,rows):
        frames.append({'message':message,'headers':headers,'rows':deepcopy(rows)})
    def calc(message,rows):emit(message,['Quantity','Value'],rows)
    def finish(prompt,answer,hint,hypotheses):
        if type(answer) is not int:raise AssertionError('Noninteger answer')
        return dict(prompt=prompt,answer=answer,hint=hint,hypotheses={k:v for k,v in hypotheses.items() if type(v) is int and v!=answer},explanation=' '.join(x['message'] for x in frames),unit=unit,frames=frames)
    if f=='ratio':
        a,b,k=p;total=(a+b)*k;ans=a*k;calc(f'{a+b} parts share {total}; one part is {k}.',[['A parts',a],['B parts',b],['Total',total]]);calc(f'A receives {a} × {k} = {ans}.',[['A',ans],['B',b*k]])
        return finish(f'Divide {total} in ratio {a}:{b}. First share?',ans,'Find the value of one part.',{'uses_ratio_only':a,'takes_total':total})
    if f=='average':
        a,b,x,y=p;ans=a*x+b*y;emit('Recover each group total before combining.',['Group','Count','Mean','Total'],[['A',a,x,a*x],['B',b,y,b*y]]);calc(f'Combined total {ans}; weighted mean is {ans}/{a+b}.',[['Total',ans],['Count',a+b]])
        return finish(f'{a} observations average {x}; {b} average {y}. Combined sum (before dividing to find the mean)?',ans,'Multiply each mean by its group size.',{'adds_means':x+y,'unweighted_total':(a+b)*(x+y)//2})
    if f in ('profit','interest','compound'):
        base=p[0]*100;r=p[1];years=1 if f=='profit' else p[2];amount=base*100
        calc(f'Original amount ₹{base}; rate {r}%.',[['Principal (paise)',amount],['Rate (%)',r]])
        for i in range(years):
            # Compound values represented exactly as rational paise; round only at final display.
            from fractions import Fraction
            amount=Fraction(amount)+Fraction(amount if f=='compound' else base*100)*r/100
            calc(f'Period {i+1}: balance {amount} paise (exact).',[['Period',i+1],['Balance (paise)',str(amount)]])
        ans=int(amount);unit='paise (truncate fractional paise only at the end)';return finish(f'₹{base}, {r}% '+('profit. Selling price' if f=='profit' else f'{f} interest for {years} years. Final balance')+' in paise? Truncate any fractional paise at the end.',ans,'Identify the base for each period.',{'simple_instead':base*100+base*r*years,'interest_only':ans-base*100})
    if f=='work_rate':
        a,b=p;g=gcd(a,b);total=a*b//g;ans=total//a+total//b;calc(f'Choose total work {total} units, a common multiple of {a} and {b}.',[['Total units',total]]);calc(f'A does {total//a}, B does {total//b}; combined rate {ans} units/day.',[['A rate',total//a],['B rate',total//b],['Combined',ans]])
        return finish(f'A finishes in {a} days, B in {b}. If total work is {total} units, how many units together per day?',ans,'Convert each time to units per day.',{'adds_days':a+b,'only_a':total//a})
    if f=='speed':
        a,b,t=p;ans=(a+b)*t;calc('Moving apart in opposite directions adds the two speeds.',[['A km/h',a],['B km/h',b],['Relative km/h',a+b]]);calc(f'After {t} hours separation is {ans} km.',[['A distance',a*t],['B distance',b*t],['Separation',ans]])
        return finish(f'Two travellers start together in opposite directions at {a} and {b} km/h. Separation after {t} hours in km?',ans,'Find each distance and add.',{'subtracts_speeds':abs(a-b)*t,'ignores_time':a+b})
    if f=='mixture':
        a,x,b,y=p;ans=a*x+b*y;emit('One litre at 1% contains one centilitre of solute.',['Mixture','Litres','%','Solute cL'],[['A',a,x,a*x],['B',b,y,b*y]]);calc(f'Total solute {ans} cL; concentration is {ans}/{a+b} percent.',[['Solute cL',ans],['Volume L',a+b]])
        return finish(f'Mix {a} L at {x}% with {b} L at {y}%. Total solute in centilitres?',ans,'Multiply each volume by its percentage number.',{'adds_percentages':x+y,'ignores_b':a*x})
    if f=='combinations':
        n,k=p;ans=comb(n,k);calc('Order is irrelevant; each unordered selection is counted once.',[['Objects',n],['Choose',k]]);calc(f'C({n},{k}) = {ans}.',[['Selections',ans]])
        return finish(f'How many unordered selections of {k} distinct objects from {n}?',ans,'Use n!/(k!(n−k)!).',{'ordered':ans*(2 if k==2 else 1),'linear':n*k})
    if f=='probability':
        a,b=p;g=gcd(a,a+b);ans=(a+b)//g;calc('Every ball is equally likely to be drawn.',[['Red',a],['Blue',b],['Total',a+b]]);calc(f'Red probability {a}/{a+b} reduces to {a//g}/{ans}.',[['Numerator',a//g],['Denominator',ans]])
        return finish(f'Bag has {a} red and {b} blue balls. Denominator of probability of red in lowest terms?',ans,'Reduce favourable/total by their gcd.',{'unreduced':a+b,'blue_only':b})
    if f=='data_interpretation':
        a,b,c=p;ans=a+b+c;emit('Read the three categories independently.',['Month','Sales'],[['Jan',a],['Feb',b],['Mar',c]]);calc(f'Quarter total {a}+{b}+{c}={ans}.',[['Total',ans]])
        return finish(f'Jan {a}, Feb {b}, Mar {c} units. Quarter total?',ans,'Sum all three months.',{'last_month':c,'omits_middle':a+c})
    if f=='number_series':
        a,d,n=p;seq=[a+i*d for i in range(n)];ans=a+n*d;emit(f'Each term changes by {d}.',['Index','Term'],[[i+1,v] for i,v in enumerate(seq)]);calc(f'Next term {seq[-1]} + ({d}) = {ans}.',[['Next',ans]])
        return finish(f'Arithmetic sequence {seq}. Next term?',ans,'Subtract adjacent terms to identify the difference.',{'repeats_last':seq[-1],'adds_first':seq[-1]+a})
    if f=='directions':
        e,n,w=p;ans=e-w;emit('East is positive x, north is positive y.',['Move','x','y'],[['Start',0,0],['East',e,0],['North',e,n],['West',ans,n]]);calc(f'Final horizontal displacement {ans}; vertical {n}.',[['x',ans],['y',n]])
        return finish(f'Walk {e} east, {n} north, {w} west. Signed horizontal displacement (east positive)?',ans,'North does not change x.',{'total_distance':e+n+w,'ignores_west':e})
    if f=='ranking':
        a,b=p;ans=b+1;emit('The ranked person occupies one position.',['Ahead','Person','Behind'],[[a,1,b]]);calc(f'From the rear, {b} people precede this person: rank {ans}.',[['Total',a+b+1],['Rear rank',ans]])
        return finish(f'{a} people ahead and {b} behind. Rank from rear (one-based)?',ans,'Include the person in the rank.',{'zero_based':b,'front_rank':a+1})
    if f=='syllogism':
        i,b,c=p;A={i};B={j for j in range(3) if b>>j&1};C={j for j in range(3) if c>>j&1};ans=int(A<=B and bool(B&C) and not bool(A&C));emit('Membership table for this finite model.',['Object','A','B','C'],[[j,int(j in A),int(j in B),int(j in C)] for j in range(3)]);calc(f'All A are B: {A<=B}. Some B are C: {bool(B&C)}. Some A are C: {bool(A&C)}. Counterexample: {bool(ans)}.',[['Counterexample',ans]])
        return finish(f'A={sorted(A)}, B={sorted(B)}, C={sorted(C)}. Is this a counterexample to “All A are B and some B are C imply some A are C”? 1 yes, 0 no.',ans,'Check both premises and whether the conclusion is false.',{'always_valid':0,'always_counterexample':1})
    if f=='boolean_logic':
        a,b,op=p;name=['AND','OR','XOR'][op];ans=[a&b,a|b,a^b][op];emit(f'{name} truth table.',['A','B','Result'],[[x,y,[x&y,x|y,x^y][op]] for x in (0,1) for y in (0,1)]);calc(f'{a} {name} {b} = {ans}.',[['Result',ans]])
        return finish(f'{a} {name} {b} (0 false, 1 true)?',ans,'Locate the corresponding truth table row.',{'uses_and':a&b,'uses_or':a|b,'uses_xor':a^b})
    if f=='pseudo_nested':
        a,b,k=p;ans=a*b*k;emit('The inner loop runs fully for each outer iteration.',['Outer iteration','Inner executions','Accumulator'],[[i,b,i*b*k] for i in range(1,a+1)]);calc(f'{a} × {b} increments of {k} gives {ans}.',[['Final',ans]])
        return finish(f's=0; repeat {a} times: repeat {b} times: s=s+{k}. Final s?',ans,'Multiply the number of executions by the increment.',{'adds_bounds':(a+b)*k,'only_inner':b*k})
    if f=='pseudo_branch':
        x,t,k=p;ans=x+k if x>=t else x-k;calc(f'Condition {x} ≥ {t} is {x>=t}.',[['x',x],['Threshold',t]]);calc(f'Only the selected branch executes; result {ans}.',[['Result',ans]])
        return finish(f'x={x}; if x >= {t}: x=x+{k}; else: x=x−{k}. Final x?',ans,'Evaluate condition before changing x.',{'both_branches':x,'wrong_branch':x-k if x>=t else x+k})
    if f.startswith('sql_'):
        with closing(sqlite3.connect(':memory:')) as db:
            if f=='sql_filter':
                m,d,o=p;rows=[(i,1+i%2,i+o) for i in range(1,7)];db.execute('CREATE TABLE t(id,dept,salary)');db.executemany('INSERT INTO t VALUES(?,?,?)',rows);q=f'SELECT id FROM t WHERE salary >= {m} AND dept = {d} ORDER BY id';emit('Input table t.',['id','dept','salary'],rows);h={'ignores_dept':sum(r[2]>=m for r in rows),'ignores_salary':sum(r[1]==d for r in rows)}
            elif f=='sql_join':
                a,b,j=p;rows=[(i+1,1) for i in range(a)]+[(a+i+1,2) for i in range(b)];db.execute('CREATE TABLE customers(id)');db.executemany('INSERT INTO customers VALUES(?)',[(1,),(2,),(3,)]);db.execute('CREATE TABLE orders(id,customer)');db.executemany('INSERT INTO orders VALUES(?,?)',rows);emit('Customers 1, 2, 3; orders below.',['order id','customer'],rows);q='SELECT c.id,o.id FROM customers c '+('LEFT JOIN' if j else 'INNER JOIN')+' orders o ON c.id=o.customer ORDER BY c.id,o.id';h={'inner_only':a+b,'customer_count':3}
            elif f=='sql_group':
                m,a,b=p;rows=[('A',a),('A',a),('B',b)];db.execute('CREATE TABLE t(dept,qty)');db.executemany('INSERT INTO t VALUES(?,?)',rows);emit('Group equal department values.',['dept','qty'],rows);q=f'SELECT dept,SUM(qty) FROM t GROUP BY dept HAVING SUM(qty)>={m} ORDER BY dept';h={'ignores_having':2,'counts_input':3}
            else:
                a,b,j=p;rows=[(i,) for i in range(a)]+[(None,)]*b;db.execute('CREATE TABLE t(v)');db.executemany('INSERT INTO t VALUES(?)',rows);emit('NULL denotes missing/unknown, not zero.',['v'],rows);q='SELECT COUNT('+('v' if j else '*')+') FROM t';h={'counts_all':a+b,'counts_known':a}
            cur=db.execute(q);out=cur.fetchall();cols=[d[0] for d in cur.description];ans=out[0][0] if f=='sql_null' else len(out);emit(q,cols,out);calc(f'Query returns {ans} '+('as its count value.' if f=='sql_null' else 'rows.'),[['Answer',ans]])
        return finish(f'Input as shown in text: {frames[0]["message"]} {rows}. Query: {q}. '+('Returned count?' if f=='sql_null' else 'Number of result rows?'),ans,'Trace the query clause by clause.',h)
    if f=='db_keys':
        a,b,x,y=p;ans=int((a,x)==(b,y));emit('Composite key (id, term) must be unique.',['id','term'],[[a,x],[b,y]]);calc(f'The two composite keys are {"equal" if ans else "different"}.',[['Duplicate',ans]])
        return finish(f'Rows ({a},{x}), ({b},{y}) with composite key (id,term). Violation? 1 yes, 0 no.',ans,'Compare both key columns together.',{'id_only':int(a==b),'term_only':int(x==y)})
    if f in ('os_fcfs','os_rr'):
        bursts=p[:3];q=p[3] if f=='os_rr' else max(bursts);remain=bursts[:];ready=[0,1,2];t=0;end=[0]*3;timeline=[]
        while ready:
            i=ready.pop(0);run=min(q,remain[i]);timeline.append([f'P{i+1}',t,t+run]);t+=run;remain[i]-=run
            if remain[i]:ready.append(i)
            else:end[i]=t
            emit(f'P{i+1} runs {run} time units; remaining {remain}.',['Process','Start','End'],timeline)
        ans=end[1]-bursts[1];calc(f'P2 completion {end[1]} minus burst {bursts[1]} (arrival zero) = waiting {ans}.',[['P2 waiting',ans]])
        return finish(f'All arrive at 0, initial order P1,P2,P3, bursts {bursts}. '+(f'Round robin quantum {q}' if f=='os_rr' else 'FCFS')+', no switch overhead. P2 total waiting time?',ans,'Completion − arrival − burst.',{'completion':end[1],'first_burst_only':bursts[0]})
    if f=='os_fifo':
        k,a,b,c=p;refs=[a,b,c,a,b,4,c];mem=[];faults=0;rows=[]
        for x in refs:
            miss=x not in mem
            if miss:
                faults+=1
                if len(mem)==k:mem.pop(0)
                mem.append(x)
            rows.append([x,','.join(map(str,mem)), 'Fault' if miss else 'Hit',faults]);emit(f'Access {x}: {"fault" if miss else "hit"}; FIFO order {mem}.',['Page','Oldest → newest','Status','Faults'],rows)
        return finish(f'Initially empty {k} frames, FIFO replacement, references {refs}. Total faults?',faults,'Hits do not reorder FIFO.',{'counts_all':len(refs),'distinct_only':len(set(refs))})
    if f=='cn_subnet':
        n=p[0];ans=2**(32-n)-2;calc(f'IPv4 /{n} leaves {32-n} host bits.',[['Network bits',n],['Host bits',32-n]]);calc(f'Exclude network and broadcast: {2**(32-n)}−2={ans}.',[['Usable hosts',ans]])
        return finish(f'Conventional IPv4 /{n} subnet. Usable host addresses excluding network and broadcast?',ans,'Compute 2^(host bits) − 2.',{'includes_reserved':ans+2,'host_bits':32-n})
    if f=='cn_latency':
        a,b,c=p;ans=(a+b-1)//b+c;calc(f'Serialization {a}/{b} ms; propagation {c} ms.',[['Kilobits',a],['Kilobits/ms',b],['Propagation ms',c]]);calc(f'Round total delay up to {ans} ms.',[['Ceiling ms',ans]])
        return finish(f'{a} kilobits at {b} kilobits/ms, propagation {c} ms, no other delays. Total delay rounded up to integer ms?',ans,'Size/rate plus propagation.',{'ignores_propagation':(a+b-1)//b,'multiplies':a*b+c})
    if f=='c_integer':
        a,b=p;ans=a//b;calc(f'int a={a}, b={b}; int q=a/b;',[['Dividend',a],['Divisor',b]]);calc(f'Quotient {ans}, remainder {a%b}.',[['q',ans],['remainder',a%b]])
        return finish(f'C: int a={a}, b={b}; int q=a/b; value of q?',ans,'Both operands are int; fractional part is discarded.',{'remainder':a%b,'rounds_up':(a+b-1)//b})
    if f in ('cpp_overload','java_dispatch'):
        t,a,b=p;ans=b if t else a;code=(f'int f(int x) {{return {a};}} int f(double x) {{return {b};}} f({"1.0" if t else "1"});' if f=='cpp_overload' else f'Base.f() returns {a}; Child extends Base and overrides instance f() to return {b}; Base x = new {"Child" if t else "Base"}(); x.f();');calc(code,[['Choice',t],['First return',a],['Second return',b]]);calc(f'{"Exact argument type selects overload" if f=="cpp_overload" else "Runtime object type selects override"}: returns {ans}.',[['Result',ans]])
        return finish(code+' Returned integer?',ans,'Inspect '+('the argument type.' if f=='cpp_overload' else 'the actual object type.'),{'always_first':a,'always_second':b})
    if f=='python_slice':
        a,b,k=p;arr=list(range(10,18));out=arr[a:b:k];ans=len(out);emit(f'a[{a}:{b}:{k}] selects indices {list(range(a,b,k))}.',['Index','Value','Selected'],[[i,v,int(i in range(a,b,k))] for i,v in enumerate(arr)]);calc(f'Slice {out} has {ans} values.',[['Length',ans]])
        return finish(f'Python a={arr}. len(a[{a}:{b}:{k}])?',ans,'Stop index is excluded.',{'includes_stop':len(arr[a:b+1:k]),'ignores_step':b-a})
    if f=='verbal_agreement':
        plural,near,context=p;heads=[('report','reports'),('student','students'),('engineer','engineers'),('manager','managers')];nouns=[('file','files'),('class','classes'),('project','projects'),('office','offices')];head=heads[context][plural];noun=nouns[context][near];sentence=f'The {head} near the {noun} ___ ready.';ans=plural
        emit('Identify the subject head, not the noun nearest the verb.',['Phrase','Role','Number'],[[head,'Subject head','Plural' if plural else 'Singular'],[noun,'Prepositional phrase','Plural' if near else 'Singular']]);calc(f'The subject head {head} takes {"are" if ans else "is"}.',[['Verb','are' if ans else 'is']])
        return finish(sentence+' Choose 0 for is, 1 for are.',ans,'The verb agrees with the subject head.',{'agrees_with_nearest_noun':near})
    if f=='git_ancestry':
        shared,main,feature=p;ans=int(main==0);emit('Both branches share the initial history.',['Shared commits','Main-only','Feature-only'],[[shared,main,feature]]);calc('Main tip is an ancestor of feature tip.' if ans else 'Both branches have unique commits; main tip is not an ancestor of feature tip.',[['Fast-forward possible',ans]])
        return finish(f'Git main and feature share {shared} commits, then main has {main} unique commits and feature has {feature}. Can main fast-forward to feature without rewriting history? 1 yes, 0 no.',ans,'Check whether main tip is an ancestor of feature tip.',{'assumes_always_fast_forward':1,'assumes_always_merge_commit':0})
    if f=='testing_boundary':
        a,w,o=p;b=a+w;x=a+o;expected=a<=x<=b;actual=a<=x<b;ans=int(expected!=actual);emit('Requirement includes both endpoints; implementation excludes upper endpoint.',['Input','Expected','Actual'],[[v,int(a<=v<=b),int(a<=v<b)] for v in [a-1,a,b,b+1,x]]);calc(f'For {x}, expected {expected}, actual {actual}; detects defect {bool(ans)}.',[['Detects defect',ans]])
        return finish(f'Requirement {a} ≤ x ≤ {b}; implementation {a} ≤ x < {b}. Does x={x} detect the bug? 1 yes, 0 no.',ans,'Compare expected and actual at the boundary.',{'assumes_any_boundary':int(x in (a,b)),'assumes_no_bug':0})
    raise ValueError('Unknown model')

def build(f,p,seed):
    t=model(f,p);return dict(family=f,seed=seed,inputs=p[:],frames=t['frames'],tick=0,done=len(t['frames'])==1,message=t['frames'][0]['message'])
def initial(f,seed):
    r=Random(seed);return build(f,[r.randint(lo,hi) for _,lo,hi in SPECS[f][3]],seed)
def transition(s,action,value=None):
    if action=='reset':return build(s['family'],s['inputs'],s['seed'])
    if action=='inputs':return build(s['family'],validate(s['family'],value),s['seed'])
    if action!='step' or s['done']:raise ValueError('No next operation')
    s=deepcopy(s);s['tick']+=1;s['done']=s['tick']==len(s['frames'])-1;s['message']=s['frames'][s['tick']]['message'];return s
def public(s):
    return dict(family=s['family'],inputs=s['inputs'],fields=[dict(label=n,min=l,max=h) for n,l,h in SPECS[s['family']][3]],frame=deepcopy(s['frames'][s['tick']]),tick=s['tick'],total_steps=len(s['frames'])-1,done=s['done'],message=s['message'])
def task(f,seed,level):
    r=Random(seed);p=[r.randint(lo,hi if level else lo+(hi-lo)//2) for _,lo,hi in SPECS[f][3]];t=model(f,p);t.pop('frames');return dict(id=f'{f}-{seed}-{level}',family=f,level=level,inputs=p,**t)
