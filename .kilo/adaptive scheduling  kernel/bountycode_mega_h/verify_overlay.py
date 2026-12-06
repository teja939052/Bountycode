from pathlib import Path
import sys,json
if len(sys.argv)!=2: raise SystemExit('usage: python verify_overlay.py REPO')
root=Path(sys.argv[1]).resolve(); source=Path(__file__).resolve().parent/'source'
if not (root/'backend').is_dir() or not (root/'frontend').is_dir():raise SystemExit('repository directories missing')
report={k:[] for k in ('identical','new','different')}
for p in sorted(source.rglob('*')):
 if not p.is_file() or p.relative_to(source).parts[0] not in ('backend','frontend'):continue
 rel=p.relative_to(source); dest=root/rel
 key='new' if not dest.exists() else 'identical' if dest.is_file() and p.read_bytes()==dest.read_bytes() else 'different'
 report[key].append(str(rel))
print(json.dumps(report,indent=2))
