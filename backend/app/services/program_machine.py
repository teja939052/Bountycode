"""Bounded teaching IR, not a C/Java/Python interpreter. JSON state; no eval/exec."""
from copy import deepcopy

MAX_STEPS = 512
MAX_PROGRAM = 128
MAX_INT = 10**12
MAX_ARRAY = 64
MAX_STRING = 256
MAX_CALL_DEPTH = 32

class MachineError(ValueError):
    pass

def integer(v):
    if type(v) is not int or abs(v) > MAX_INT:
        raise MachineError('integer outside supported range')
    return v

def value(v):
    if type(v) is bool: return v
    if type(v) is int: return integer(v)
    if type(v) is str and len(v) <= MAX_STRING: return v
    if type(v) is list and len(v) <= MAX_ARRAY:
        return [integer(x) for x in v]
    raise MachineError('unsupported value')

def expr(e, variables, depth=0):
    if depth > 16 or not isinstance(e, dict): raise MachineError('invalid expression')
    kind = e.get('kind')
    def sub(x): return expr(x, variables, depth+1)
    if kind == 'literal': return value(e.get('value'))
    if kind == 'variable':
        if e.get('name') not in variables: raise MachineError('undefined variable')
        return deepcopy(variables[e['name']])
    if kind == 'array_access':
        arr = variables.get(e.get('array')); i = integer(sub(e.get('index')))
        if type(arr) is not list or not 0 <= i < len(arr): raise MachineError('array index out of bounds')
        return arr[i]
    if kind == 'length':
        arr = variables.get(e.get('array'))
        if type(arr) is not list: raise MachineError('expected array')
        return len(arr)
    if kind != 'binary': raise MachineError('unsupported expression')
    op = e.get('operator'); a = sub(e.get('left'))
    if op in ('and','or'):
        if type(a) is not bool: raise MachineError('expected boolean')
        if (op == 'and' and not a) or (op == 'or' and a): return a
        b = sub(e.get('right'))
        if type(b) is not bool: raise MachineError('expected boolean')
        return b
    b = sub(e.get('right'))
    if op in ('==','!='):
        eq = type(a) is type(b) and a == b
        return eq if op == '==' else not eq
    a,b = integer(a),integer(b)
    if op == '+': return integer(a+b)
    if op == '-': return integer(a-b)
    if op == '*': return integer(a*b)
    if op in ('//','%'):
        if b == 0: raise MachineError('division by zero')
        return integer(a//b if op == '//' else a%b)
    if op == '<': return a<b
    if op == '<=': return a<=b
    if op == '>': return a>b
    if op == '>=': return a>=b
    raise MachineError('unsupported operator')

def initialize(program, variables=None):
    if not isinstance(program,list) or not 1 <= len(program) <= MAX_PROGRAM: raise MachineError('invalid program size')
    for ins in program:
        if not isinstance(ins,dict) or ins.get('op') not in ('assign','array_assign','print','branch','jump','call','return','halt'):
            raise MachineError('unsupported instruction')
        for key in ('target','if_true','if_false'):
            if key in ins and (type(ins[key]) is not int or not 0 <= ins[key] < len(program)):
                raise MachineError('invalid jump target')
        if ins['op']=='branch' and not {'if_true','if_false'} <= ins.keys(): raise MachineError('missing branch target')
        if ins['op']=='jump' and 'target' not in ins: raise MachineError('missing jump target')
        if ins['op']=='call':
            if type(ins.get('target')) is not int or not 0 <= ins['target'] < len(program):
                raise MachineError('invalid call target')
            if 'arguments' in ins and type(ins['arguments']) is not dict:
                raise MachineError('call arguments must be an object')
        if ins['op']=='return' and 'expression' in ins and type(ins['expression']) is not dict:
            raise MachineError('invalid return expression')
    initial = {k:value(v) for k,v in (variables or {}).items()}
    return {'program':deepcopy(program),'initial':initial,'history':[{
        'pc':0,'variables':deepcopy(initial),'output':[],'status':'running','event':None,
        'call_stack':[{
            'frame_id':'main:0','function':'main','params':{},'locals':{},
            'return_address':None,'return_variable':None,'status':'active',
        }],
    }],'cursor':0}

def step(state):
    s=deepcopy(state); i=s['cursor']; old=s['history'][i]
    if old['status']!='running': return s
    if i+1 < len(s['history']): s['cursor']+=1; return s
    new=deepcopy(old); pc=old['pc']; ins=s['program'][pc]; op=ins['op']; v=new['variables']
    new.setdefault('call_stack',[{
        'frame_id':'main:0','function':'main','params':{},'locals':{},
        'return_address':None,'return_variable':None,'status':'active',
    }])
    new['pc']=pc+1; new['event']={'pc':pc,'op':op,'changed':[]}
    active = new['call_stack'][-1]
    scope = dict(v)
    scope.update(active.get('locals', {}))

    def assign_visible(name, result):
        if len(new['call_stack']) > 1:
            active.setdefault('locals', {})[name] = result
        else:
            v[name] = result

    try:
        if i>=MAX_STEPS: raise MachineError('step limit reached')
        if op=='assign':
            name=ins.get('variable')
            if not isinstance(name,str) or not name.isidentifier(): raise MachineError('invalid variable')
            assign_visible(name, expr(ins.get('expression'),scope))
        elif op=='array_assign':
            name=ins.get('array'); arr=scope.get(name); idx=integer(expr(ins.get('index'),scope))
            if type(arr) is not list or not 0<=idx<len(arr): raise MachineError('array index out of bounds')
            arr[idx]=integer(expr(ins.get('value'),scope))
        elif op=='print': new['output'].append(expr(ins.get('expression'),scope))
        elif op=='branch':
            cond=expr(ins.get('condition'),scope)
            if type(cond) is not bool: raise MachineError('branch requires boolean')
            new['pc']=ins['if_true' if cond else 'if_false']; new['event']['condition']=cond
        elif op=='jump': new['pc']=ins['target']
        elif op=='call':
            if len(new['call_stack']) >= MAX_CALL_DEPTH: raise MachineError('call depth limit reached')
            arguments = {name: expr(argument, scope) for name, argument in (ins.get('arguments') or {}).items()}
            function = ins.get('function')
            if not isinstance(function, str) or not function.strip(): raise MachineError('invalid function name')
            frame_id = f"{function}:{i}"
            new['call_stack'].append({
                'frame_id':frame_id,'function':function,'params':arguments,
                'locals':dict(arguments),'return_address':ins.get('return_address', pc + 1),
                'return_variable':ins.get('return_variable'),'status':'active',
            })
            new['pc']=ins['target']
            new['event'].update(kind='method_entry', function=function, frame_id=frame_id, parameters=arguments)
        elif op=='return':
            if len(new['call_stack']) == 1: raise MachineError('return outside method')
            returned = expr(ins['expression'], scope) if ins.get('expression') is not None else None
            removed = new['call_stack'].pop()
            caller = new['call_stack'][-1]
            return_variable = removed.get('return_variable')
            if return_variable:
                if len(new['call_stack']) > 1:
                    caller.setdefault('locals', {})[return_variable] = returned
                else:
                    v[return_variable] = returned
            new['pc']=removed.get('return_address', pc + 1)
            new['event'].update(kind='method_return', function=removed.get('function'), frame_id=removed.get('frame_id'), return_value=returned, frame_removed=True)
        elif op=='halt': new['status']='halted'; new['pc']=pc
        if new['pc']>=len(s['program']): new['status']='halted'
        new['event']['changed']=[k for k in v if k not in old['variables'] or v[k]!=old['variables'][k]]
    except MachineError as e:
        new=deepcopy(old); new.update(status='error',event={'pc':pc,'op':op,'error':str(e),'changed':[]})
    s['history'].append(new); s['cursor']+=1
    return s

def transition(state, action):
    if action=='step_forward': return step(state)
    s=deepcopy(state)
    if action=='step_backward': s['cursor']=max(0,s['cursor']-1)
    elif action=='reset': return initialize(s['program'],s['initial'])
    else: raise MachineError('unsupported action')
    return s

def public_view(state):
    # Only current state, not future snapshots or grading answers.
    i=state['cursor']; frame=deepcopy(state['history'][i]); frame['step']=i
    frame['call_frames']=[{
        'frame_id': item.get('frame_id'),
        'function': item.get('function'),
        'params': deepcopy(item.get('params', {})),
        'locals': deepcopy(item.get('locals', {})),
        'return_address': item.get('return_address'),
        'status': item.get('status', 'active'),
    } for item in frame.get('call_stack', [])]
    frame.pop('call_stack', None)
    frame.pop('program', None)
    frame.pop('initial', None)
    frame['allowed_actions']=['reset']+(['step_backward'] if i else [])+(['step_forward'] if frame['status']=='running' else [])
    return frame

def run(state):
    while public_view(state)['status']=='running': state=step(state)
    return state

def literal(v): return {'kind':'literal','value':v}
def var(n): return {'kind':'variable','name':n}
def binary(op,a,b): return {'kind':'binary','operator':op,'left':a,'right':b}
def assign(n,e): return {'op':'assign','variable':n,'expression':e}
def loop_program(limit, inclusive=True):
    if type(limit) is not int or not 0<=limit<=50 or type(inclusive) is not bool: raise MachineError('invalid loop parameter')
    return [assign('sum',literal(0)),assign('i',literal(1)),{'op':'branch','condition':binary('<=' if inclusive else '<',var('i'),literal(limit)),'if_true':3,'if_false':6},assign('sum',binary('+',var('sum'),var('i'))),assign('i',binary('+',var('i'),literal(1))),{'op':'jump','target':2},{'op':'print','expression':var('sum')},{'op':'halt'}]

def binary_search_program():
    # Sorted integer array and target are trusted experiment inputs; any matching index is valid.
    mid={'kind':'array_access','array':'a','index':var('mid')}
    return [assign('lo',literal(0)),assign('hi',binary('-',{'kind':'length','array':'a'},literal(1))),assign('found',literal(-1)),{'op':'branch','condition':binary('<=',var('lo'),var('hi')),'if_true':4,'if_false':13},assign('mid',binary('//',binary('+',var('lo'),var('hi')),literal(2))),{'op':'branch','condition':binary('==',mid,var('target')),'if_true':6,'if_false':8},assign('found',var('mid')),{'op':'jump','target':13},{'op':'branch','condition':binary('<',mid,var('target')),'if_true':9,'if_false':11},assign('lo',binary('+',var('mid'),literal(1))),{'op':'jump','target':3},assign('hi',binary('-',var('mid'),literal(1))),{'op':'jump','target':3},{'op':'print','expression':var('found')},{'op':'halt'}]
