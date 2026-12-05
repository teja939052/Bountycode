"""Explicit release-evidence checker, never manufactures test attestations."""
REQUIRED=('content_review','canonical_mapping','auth_ownership','postgres_migrations','rls','evidence_atomicity','retry_concurrency','scheduler','rewards','compiler_isolation','payment_reconciliation','browser_e2e','load_test','backup_restore','monitoring','rollback')
def release_gate(report,commit):
    if not isinstance(commit,str) or len(commit)<7: raise ValueError('commit required')
    failures=[]
    for name in REQUIRED:
        r=report.get(name,{})
        if not isinstance(r,dict) or r.get('status')!='PASS' or r.get('commit')!=commit or not isinstance(r.get('artifact'),str) or not r['artifact'].strip(): failures.append(name)
    return {'eligible_for_manual_release_review':not failures,'blockers':failures,'commit':commit}
