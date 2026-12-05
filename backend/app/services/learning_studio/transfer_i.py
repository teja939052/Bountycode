"""Original parameterized transfer tasks. Editorial candidates only; not canonical assessments."""
from random import Random
from fractions import Fraction
from dataclasses import dataclass

@dataclass(frozen=True)
class Task:
    family: str
    prompt: str
    answer: int
    hints: tuple[str,str]
    explanation: str
    misconception: str
    def public(self): return {'family':self.family,'prompt':self.prompt}

def generate(family, seed):
    r=Random(seed)
    def task(p,a,h1,h2,e,m): return Task(family,p,a,(h1,h2),e,m)
    if family=='lower_bound':
        a=sorted(r.sample(range(1,80),8)); t=r.randint(0,81); k=sum(x<t for x in a)
        return task(f'In {a}, find the first zero-based index with value >= {t}; return {len(a)} if none.',k,'Do not require equality.','Count values strictly below the target.',f'{k} values precede the first qualifying position.','membership_vs_boundary')
    if family=='range_sum':
        a=[r.randint(-9,12) for _ in range(7)]; l=r.randint(1,4); h=r.randint(l,6); s=sum(a[l:h+1])
        return task(f'Array {a}. Sum indices {l} through {h}, inclusive.',s,'Include both endpoints.','Subtract prefix before left from prefix through right.',f'Sum of {a[l:h+1]} = {s}.','prefix_boundary')
    if family=='exact_sum':
        a=[r.randint(-4,5) for _ in range(6)]; t=r.randint(-4,8); s=sum(sum(a[i:j])==t for i in range(6) for j in range(i+1,7))
        return task(f'Array {a}. How many nonempty contiguous subarrays sum to {t}?',s,'Negative values invalidate a monotonic window.','Count earlier prefix values equal to current prefix minus target.',f'Enumerating all 21 nonempty ranges gives {s} matches.','window_monotonicity')
    if family=='work_rate':
        a,b=r.randint(2,9),r.randint(2,9); total=r.randint(4,9)*(a+b); ans=total//(a+b)
        return task(f'A produces {a} units/hour and B {b}. Both work continuously. Hours to produce {total} units?',ans,'Combine rates, not durations.','Divide total output by combined hourly output.',f'{total}/({a}+{b}) = {ans}.','rate_vs_duration')
    if family=='join_count':
        a=[r.randint(1,4) for _ in range(4)]; b=[r.randint(1,4) for _ in range(5)]; ans=sum(max(1,b.count(x)) for x in a)
        return task(f'Left keys {a}, right keys {b}. SQL LEFT JOIN on key equality, no WHERE. How many result rows?',ans,'Unmatched left rows survive.','Each left row contributes max(1, number of right matches).',f'Contributions {[max(1,b.count(x)) for x in a]} sum to {ans}.','join_multiplicity')
    if family=='lost_update':
        start=r.randint(0,20); a,b=r.randint(1,6),r.randint(1,6)
        return task(f'Counter starts at {start}. A reads it, B reads it, A writes its read value + {a}, B writes its read value + {b}. Final counter?',start+b,'Each thread has its own saved read.','The final write overwrites A’s update.',f'B saved {start} and writes {start+b}.','atomicity_assumption')
    if family=='loop_count':
        n=r.randint(3,12); ans=n*(n-1)//2
        return task(f'for i = 0..{n-1}, inner loop j = 0..i-1 (empty if i=0). Total inner executions?',ans,'Inner count depends on i.','Sum 0+1+...+(n-1).',f'Triangular sum = {ans}.','nested_loop_constant_bound')
    if family=='stack_depth':
        ops=[]; d=0; peak=0
        for _ in range(12):
            push=d==0 or r.random()<.6; ops.append('push' if push else 'pop'); d+=1 if push else -1; peak=max(peak,d)
        return task(f'Initially empty stack. Operations: {", ".join(ops)}. Maximum depth at any point?',peak,'Track depth after every operation.','Keep maximum depth, not final depth.',f'The highest intermediate depth is {peak}.','peak_vs_final')
    if family=='conditional_probability':
        n=r.randint(4,12); a=r.randint(1,n-1); b=r.randint(1,10)
        return task(f'Bag contains {a} red circles and {n-a} blue circles, plus {b} red squares. Given a circle was selected, how many equally likely objects are in the conditional sample space?',n,'Condition restricts possible outcomes.','Count circles only.',f'{a}+{n-a} = {n}; squares are excluded.','conditional_denominator')
    if family=='pointer_offset':
        n=r.randint(4,15); i=r.randint(0,n-2); j=r.randint(i+1,n-1); size=r.choice([2,4,8])
        return task(f'In a C array with element size {size} bytes, p points to a[{i}], q to a[{j}]. What is q-p in elements?',j-i,'Pointer subtraction in the same array counts elements.','Subtract indices, not byte addresses.',f'{j}-{i}={j-i}.','bytes_vs_elements')
    if family=='mutable_alias':
        a,b=r.randint(1,8),r.randint(1,8)
        return task(f'Python: x=[{a}]; y=x; y.append({b}); z=x[:]; z.append(99). What is len(x)?',2,'Assignment aliases, slicing copies the outer list.','Only y.append changes x.', 'x and y share a list; z is a separate list.','assignment_copies')
    if family=='dag_ready':
        n=r.randint(4,8); edges=[(i,j) for i in range(n) for j in range(i+1,n) if r.random()<.35]; done={0}; ans=sum(i not in done and all(u in done for u,v in edges if v==i) for i in range(n))
        return task(f'Tasks 0..{n-1}; prerequisite edges {edges} (u before v). Only task 0 is complete. How many unfinished tasks are ready?',ans,'All prerequisites must be complete.','Check incoming edges to each unfinished task.',f'{ans} unfinished tasks have no unfinished predecessor.','any_vs_all_prerequisites')
    raise ValueError('unknown task family')

FAMILIES=('lower_bound','range_sum','exact_sum','work_rate','join_count','lost_update','loop_count','stack_depth','conditional_probability','pointer_offset','mutable_alias','dag_ready')
