from backend import engine,advanced,domains
import json
from pathlib import Path
registry={k:dict(name=v[0],description=v[1],group=v[2].split('.')[0],renderer='domain' if k in domains.META else 'advanced' if k in advanced.META else 'base') for k,v in engine.FAMILIES.items()}
Path(__file__).with_name('frontend').joinpath('registry.js').write_text('// Generated directly from executable backend FAMILIES; do not hand edit.\nexport const registry='+json.dumps(registry,ensure_ascii=False,separators=(',',':'))+';\n')
