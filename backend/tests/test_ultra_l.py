import json,os,random,shutil,subprocess,tempfile,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'app/data/intake/experience_v1/ultra_l'

def _wsl_path(value):
    return subprocess.check_output(
        ['wsl.exe','-d',os.environ.get('BOUNTYFORGE_NATIVE_WSL','Ubuntu'),'--','wslpath','-a',str(value).replace('\\','/')],
        text=True,
    ).strip()

def _run(argv, **kwargs):
    if os.name != 'nt' or (not (len(argv[0])>2 and argv[0][1]==':') and shutil.which(argv[0])):
        return subprocess.run(argv, **kwargs)
    distro=os.environ.get('BOUNTYFORGE_NATIVE_WSL','Ubuntu')
    converted=[_wsl_path(arg) if isinstance(arg,str) and len(arg)>2 and arg[1]==':' else arg for arg in argv]
    return subprocess.run(['wsl.exe','-d',distro,'--',*converted], **kwargs)

def _check_output(argv, **kwargs):
    if os.name != 'nt' or (not (len(argv[0])>2 and argv[0][1]==':') and shutil.which(argv[0])):
        return subprocess.check_output(argv, **kwargs)
    distro=os.environ.get('BOUNTYFORGE_NATIVE_WSL','Ubuntu')
    converted=[_wsl_path(arg) if isinstance(arg,str) and len(arg)>2 and arg[1]==':' else arg for arg in argv]
    return subprocess.check_output(['wsl.exe','-d',distro,'--',*converted], **kwargs)
p=json.loads((R/'practice.json').read_text(encoding='utf-8'));k=json.loads((R/'keys.private.json').read_text(encoding='utf-8'));c=json.loads((R/'catalog.json').read_text(encoding='utf-8'));assert len(c)==604 and len({x['planning_id'] for x in c})==604
assert len(p)==len(k)==32 and len({x['domain'] for x in p})==16
assert all(x['id'] in k and len(k[x['id']]['hints'])==2 and x['publication_status']=='UNPUBLISHED' for x in p)
print('32 exercises; 16 domains; 64 hints; 604 catalog IDs validated')
subprocess.run([sys.executable,str(R/'sql_lab.py')],check=True);print('4 SQL fixture checks passed')
with tempfile.TemporaryDirectory() as t:
 t=Path(t);ref=R
 for cmd in [['gcc','-std=c11','-Wall','-Wextra',str(ref/'range_sum.c'),'-o',str(t/'c')],['g++','-std=c++17','-Wall','-Wextra',str(ref/'range_sum.cpp'),'-o',str(t/'cpp')],['javac','-d',str(t),str(ref/'RangeSum.java')]]:_run(cmd,check=True)
 rng=random.Random(85);cases=[([],[(0,0)]),([10**9]*10,[(0,10),(2,2)])]
 for _ in range(18):
  a=[rng.randint(-100,100) for _ in range(rng.randrange(1,40))];qs=[tuple(sorted(rng.choices(range(len(a)+1),k=2))) for _ in range(10)];cases.append((a,qs))
 for cmd in [[str(t/'c')],[str(t/'cpp')],['java','-cp',str(t),'RangeSum'],[sys.executable,str(ref/'range_sum.py')]]:
  for a,qs in cases:
   inp=f'{len(a)} {len(qs)}\n'+ ' '.join(map(str,a))+'\n'+'\n'.join(f'{l} {r}' for l,r in qs)+'\n'; expected=[sum(a[l:r]) for l,r in qs];out=(subprocess.check_output(cmd,input=inp,text=True,timeout=5) if cmd[0]==sys.executable else _check_output(cmd,input=inp,text=True,timeout=5));assert list(map(int,out.split()))==expected
 print('80 cross-language reference executions passed (20 cases x 4 languages)')
