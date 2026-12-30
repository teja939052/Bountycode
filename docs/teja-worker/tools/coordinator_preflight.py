#!/usr/bin/env python3
"""Read-only multi-delivery preflight. Never extracts or patches a repository."""
from __future__ import annotations
import argparse, importlib.util, json, pathlib, subprocess, sys, zipfile

def run_git(repo, *args):
    result=subprocess.run(['git','-C',str(repo),*args],capture_output=True,text=True,check=False)
    if result.returncode: raise ValueError(f'git {args[0]} failed: {result.stderr.strip()}')
    return result.stdout.strip()

def load_validator(kit):
    spec=importlib.util.spec_from_file_location('teja_check_delivery',kit/'tools/check_delivery.py')
    if spec is None or spec.loader is None: raise ValueError('missing kit validator')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def inspect(kit, repo, archives):
    kit,repo=pathlib.Path(kit).resolve(),pathlib.Path(repo).resolve()
    scope=json.loads((kit/'work-orders.json').read_text());base=scope['base_commit']
    lock=json.loads((kit/'source-lock.json').read_text())
    if lock['base_commit']!=base: raise ValueError('kit base mismatch')
    if run_git(repo,'rev-parse','HEAD')!=base: raise ValueError('HEAD does not equal pinned baseline; reissue work orders before applying')
    if run_git(repo,'status','--porcelain','--untracked-files=all'): raise ValueError('checkout is dirty; use an isolated clean worktree')
    validator=load_validator(kit);seen_orders=set();claims={};deliveries=[]
    for archive in archives:
        summary=validator.validate(archive,root=kit)
        with zipfile.ZipFile(archive) as z: manifest=json.loads(z.read('manifest.json'))
        order=summary['work_order']
        if order in seen_orders: raise ValueError(f'duplicate work order: {order}')
        seen_orders.add(order)
        for change in manifest['changes']:
            path=change['path'];key=path.casefold()
            if key in claims: raise ValueError(f'path collision: {path} between {claims[key]} and {order}')
            claims[key]=order
            blob=run_git(repo,'rev-parse',f'HEAD:{path}')
            if blob!=change['base_blob_sha1']: raise ValueError(f'current Git blob differs: {path}')
        deliveries.append({'archive':str(archive),'summary':summary,'changed_paths':[c['path'] for c in manifest['changes']]})
    return {'result':'STRUCTURE_AND_BASELINE_PASS_ONLY','base_commit':base,'deliveries':deliveries,'missing_orders':sorted(set(scope['scopes'])-seen_orders),'total_changed_paths':len(claims),'integration_ready':False,'next_gate':'Review diffs, run product tests and verified learner journeys, obtain source and human review approval; never auto-merge.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kit',required=True,type=pathlib.Path);p.add_argument('--repo',required=True,type=pathlib.Path);p.add_argument('archives',nargs='+',type=pathlib.Path);a=p.parse_args()
    try: print(json.dumps(inspect(a.kit,a.repo,a.archives),indent=2));return 0
    except Exception as e: print(f'PREFLIGHT FAILED: {e}',file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
