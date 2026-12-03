"""Copy only new source/intake files, refusing collisions. Never publishes content."""
from pathlib import Path
import argparse, shutil
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--apply',action='store_true');args=p.parse_args();root=Path(__file__).resolve().parent;repo=args.repo.resolve()
if not (repo/'backend/app').is_dir() or not (repo/'frontend/src').is_dir():raise SystemExit('Not a BountyCode repository root')
items=[]
for src in sorted((root/'frontend').rglob('*')):
    if src.is_file():items.append((src,repo/src.relative_to(root)))
for src in sorted((root/'content_intake').glob('*.json')):items.append((src,repo/'backend/app/data/intake/experience_v1'/src.name))
for src,dst in items:
    if not dst.resolve().is_relative_to(repo):raise SystemExit(f'Unsafe destination: {dst}')
    if dst.exists() and (not dst.is_file() or src.read_bytes()!=dst.read_bytes()):raise SystemExit(f'Conflict; nothing copied: {dst}')
for src,dst in items:
    print(('identical' if dst.exists() else 'copy' if args.apply else 'would copy'),dst.relative_to(repo))
    if args.apply and not dst.exists():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
print('No registry edits or trust promotion.')
