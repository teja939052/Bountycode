"""Offline evidence integrity checks; never an automatic deployment approval."""
import hashlib,json,re
from pathlib import Path
GATES=('content_review','canonical_mapping','auth_ownership','postgres_migrations','rls','evidence_atomicity','retry_concurrency','scheduler','rewards','compiler_isolation','payment_reconciliation','browser_e2e','load_test','backup_restore','monitoring','rollback','live_tutor','frontend_build','company_provenance')
def verify(root,report,commit):
    root=Path(root).resolve(); failures={}
    if not isinstance(commit,str) or not re.fullmatch('[0-9a-f]{40}',commit): raise ValueError('full git commit required')
    if not isinstance(report,dict): raise ValueError('report must be an object')
    for gate in GATES:
        r=report.get(gate)
        if not isinstance(r,dict) or r.get('status')!='PASS' or r.get('commit')!=commit:
            failures[gate]='missing matching attestation'; continue
        try:
            p=(root/r['artifact']).resolve(); p.relative_to(root)
            if not p.is_file() or p.stat().st_size==0: raise ValueError()
            if hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256']: raise ValueError()
        except (KeyError,TypeError,ValueError,OSError): failures[gate]='invalid evidence file or digest'
    return {'commit':commit,'eligible_for_manual_review':not failures,'blockers':failures,'automatic_release_approved':False}
