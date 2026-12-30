#!/usr/bin/env python3
"""Read-only structural validation of Teja Worker ZIPs; never applies a patch."""
from __future__ import annotations
import argparse, hashlib, json, pathlib, re, stat, sys, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
MAX_FILES=100
MAX_MEMBER=8*1024*1024
MAX_TOTAL=32*1024*1024
REPORT_REQUIRED={'reports/REPORT.md','reports/TESTS.md','reports/CONTRACT_GAPS.md'}
REPORT_EXT={'.md','.txt','.csv','.json','.py','.ts','.tsx','.patch','.diff','.log'}
class Invalid(Exception): pass

def require(condition, message):
    if not condition: raise Invalid(message)

def safe_path(name):
    require(isinstance(name,str) and 0<len(name)<=350, 'invalid member name')
    require(not any(ch in name for ch in ('\\',':','\x00')) and not name.startswith('/'),f'unsafe member: {name!r}')
    require(not any(ord(ch)<32 for ch in name), 'control character in name')
    p=pathlib.PurePosixPath(name)
    require(str(p)==name and all(x not in ('','.','..') for x in name.split('/')), f'noncanonical path: {name}')
    return p

def strict_json(data):
    def pairs(items):
        obj={}
        for k,v in items:
            require(k not in obj, f'duplicate JSON key {k}')
            obj[k]=v
        return obj
    return json.loads(data,object_pairs_hook=pairs)

def validate(archive, root=ROOT):
    scope=json.loads((root/'work-orders.json').read_text())
    lock=json.loads((root/'source-lock.json').read_text())
    base=scope['base_commit']
    require(lock['base_commit']==base,'kit baseline mismatch')
    baseline={f['path'].removeprefix('baseline-source/'):f['git_blob_sha1'] for f in lock['files'] if f['path'].startswith('baseline-source/') and f['source_ref']==base}
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist(); require(len(infos)<=MAX_FILES,'too many members')
        seen={}; casefold=set(); total=0
        for i in infos:
            # Directory entries are allowed only if canonical; files are the only payloads.
            name=i.filename[:-1] if i.is_dir() else i.filename
            p=safe_path(name)
            require(name.casefold() not in casefold,f'duplicate or case-colliding member: {name}')
            casefold.add(name.casefold())
            mode=(i.external_attr>>16)&0xffff
            if i.is_dir():
                require(not stat.S_ISLNK(mode) and p.parts[0] in ('changes','reports'),'unsafe directory')
                continue
            require(stat.S_IFMT(mode) in (0,stat.S_IFREG),f'nonregular member: {name}')
            require(not i.flag_bits & 1,'encrypted member unsupported')
            require(i.file_size<=MAX_MEMBER,f'member too large: {name}')
            total+=i.file_size; require(total<=MAX_TOTAL,'archive too large')
            seen[name]=i
        require('manifest.json' in seen,'missing manifest.json')
        require(REPORT_REQUIRED<=set(seen),'missing required reports')
        require(seen['manifest.json'].file_size<=64*1024,'manifest too large')
        m=strict_json(z.read('manifest.json').decode('utf-8'))
        require(isinstance(m,dict) and m.get('schema_version')==1,'invalid schema')
        require(m.get('base_commit')==base,'delivery base is stale or unrecognized')
        order=m.get('work_order'); require(isinstance(order,str) and order in scope['scopes'],'unknown work order')
        require(m.get('review_status') in ('CANDIDATE_UNPUBLISHED','BLOCKED'),'review status must not claim approval')
        require(m.get('test_status') in ('UNRUN','BLOCKED','PASS','FAIL','PARTIAL'),'invalid test status')
        changes=m.get('changes'); require(isinstance(changes,list),'changes must be list')
        require(len(changes)<=len(scope['scopes'][order]),'too many changed files')
        expected=set()
        for c in changes:
            require(isinstance(c,dict),'invalid change entry'); path=c.get('path'); safe_path(path)
            require(path in scope['scopes'][order],f'out of scope: {path}')
            require(path in baseline and c.get('base_blob_sha1')==baseline[path],f'baseline blob mismatch: {path}')
            member='changes/'+path
            require(member not in expected and member in seen,f'missing or duplicate changed path: {path}')
            expected.add(member)
            payload=z.read(member); payload.decode('utf-8')
            claimed=c.get('sha256'); require(isinstance(claimed,str) and re.fullmatch(r'[a-f0-9]{64}',claimed) is not None,f'invalid digest: {path}')
            require(hashlib.sha256(payload).hexdigest()==claimed,f'content digest mismatch: {path}')
            blob=hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
            require(blob!=baseline[path],f'unchanged file should be omitted: {path}')
        actual={n for n in seen if n.startswith('changes/')}
        require(actual==expected,'undeclared changed file')
        for name in seen:
            if name=='manifest.json' or name in expected: continue
            require(name.startswith('reports/') and pathlib.PurePosixPath(name).suffix.lower() in REPORT_EXT,f'unexpected member: {name}')
            z.read(name).decode('utf-8')
        require(not (m['review_status']=='CANDIDATE_UNPUBLISHED' and not changes),'empty candidate; use BLOCKED for audit-only handoff')
        return {'work_order':order,'changed_files':len(changes),'reported_test_status':m['test_status'],'review_status':m['review_status']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=pathlib.Path);args=p.parse_args()
    try: result=validate(args.archive)
    except (Invalid,ValueError,TypeError,KeyError,UnicodeError,OSError,zipfile.BadZipFile,RuntimeError) as e:
        print('FAIL:',e,file=sys.stderr); return 1
    print('PASS (structure, baseline and scope only):',json.dumps(result)); print('Still requires human/integration review, actual tests and release approval.');return 0
if __name__=='__main__': raise SystemExit(main())
