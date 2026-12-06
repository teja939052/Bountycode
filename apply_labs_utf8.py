import argparse, json, pathlib

p = argparse.ArgumentParser()
p.add_argument('input_root', type=pathlib.Path)
p.add_argument('output_root', type=pathlib.Path)
args = p.parse_args(['backend/app/data/intake/experience_v1/', 'patched-preview-batchC'])

patch = json.loads(pathlib.Path('lesson-lab-patches.json').read_text(encoding='utf-8'))
seen = set()
files = []
if args.output_root.exists():
    raise SystemExit('Output must not exist')

input_root = args.input_root
for path in input_root.rglob('lessons/*.json'):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list):
        continue
    for lesson in data:
        if not isinstance(lesson, dict):
            continue
        k = lesson.get('planning_id')
        if k not in patch:
            continue
        if k in seen or lesson.get('lab') or lesson.get('trust_status') != 'UNVERIFIED' or lesson.get('publication_status') != 'UNPUBLISHED':
            raise SystemExit(f'Conflict or non-draft: {k}')
        lesson['lab'] = patch[k]
        lesson['interaction']['mode'] = 'editable_lab_and_guided_trace'
        seen.add(k)
        changed = True
    if changed:
        files.append((path.relative_to(input_root), data))

if seen != set(patch):
    raise SystemExit(f'Missing IDs: {sorted(set(patch)-seen)}')

for path, data in files:
    dst = args.output_root / path
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(f'Patched {len(seen)} draft lessons across {len(files)} files. Revalidate pack manifests before import.')