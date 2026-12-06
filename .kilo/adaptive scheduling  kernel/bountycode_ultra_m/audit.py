import argparse,json
from pathlib import Path
from production_m.overlay import inspect
from production_m.release import verify
p=argparse.ArgumentParser(); p.add_argument('--repo',required=True); p.add_argument('--commit',required=True); p.add_argument('--evidence',default='release-evidence.json'); a=p.parse_args()
base=Path(__file__).resolve().parent; evidence=Path(a.evidence).resolve(); result={'overlay':inspect(a.repo,sorted((base/'upstream').glob('*.zip'))),'release':verify(evidence.parent,json.loads(evidence.read_text()),a.commit)}
print(json.dumps(result,indent=2)); raise SystemExit(0 if result['release']['eligible_for_manual_review'] and not result['overlay']['archive_conflicts'] and not result['overlay']['target_conflicts'] else 1)
