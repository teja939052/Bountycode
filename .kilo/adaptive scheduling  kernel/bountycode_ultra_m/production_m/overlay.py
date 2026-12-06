"""Read-only overlay analysis; no target writes or extraction."""
from pathlib import Path,PurePosixPath
import hashlib,zipfile

def inspect(target,archives):
    target=Path(target).resolve(); entries={}; conflicts=[]; ignored=[]
    for archive in archives:
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.is_dir(): continue
                p=PurePosixPath(info.filename)
                if p.is_absolute() or '..' in p.parts or '\\' in info.filename or (info.external_attr>>16)&0o170000==0o120000: raise ValueError('unsafe archive entry')
                if p.parts[0]=='source': p=PurePosixPath(*p.parts[1:])
                if not p.parts or p.parts[0] not in ('backend','frontend'): ignored.append(info.filename); continue
                path=str(p); digest=hashlib.sha256(z.read(info)).hexdigest()
                if path in entries and entries[path]['sha256']!=digest: conflicts.append({'path':path,'first':entries[path]['archive'],'second':Path(archive).name})
                else: entries[path]={'sha256':digest,'archive':Path(archive).name}
    for path,r in entries.items():
        p=(target/path).resolve(); p.relative_to(target)
        r['status']='new' if not p.exists() else 'identical' if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'] else 'target_conflict'
    return {'entries':entries,'archive_conflicts':conflicts,'ignored_count':len(ignored),'target_conflicts':[p for p,r in entries.items() if r['status']=='target_conflict']}
