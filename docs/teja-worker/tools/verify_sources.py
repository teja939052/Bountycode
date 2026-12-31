#!/usr/bin/env python3
import hashlib, json, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
lock=json.loads((root/'source-lock.json').read_text())
for entry in lock['files']:
    f=root/entry['path']; b=f.read_bytes()
    actual=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    if actual!=entry['git_blob_sha1']:
        raise SystemExit(f'FAIL: {entry["path"]}')
print(f'PASS: {len(lock["files"])} Git blobs verified.')
