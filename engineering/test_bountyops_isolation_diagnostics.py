import json, unittest
from unittest.mock import patch
from bountyops_sandbox import CandidateSandbox, SandboxResult, isolation_diagnostics
from bountyops_isolation_diagnostics import report

class IsolationDiagnosticsTests(unittest.TestCase):
 def test_diagnostics_have_fixed_safe_schema(self):
  d=isolation_diagnostics(); self.assertEqual(set(d), {'platform','bubblewrap','python','runtime_libs','libseccomp'})
  self.assertTrue(set(d.values()) <= {'PASS','FAIL','MISSING','UNKNOWN'})
 def test_missing_bwrap_is_specific(self):
  with patch('bountyops_sandbox._runtime', side_effect=RuntimeError), patch('bountyops_sandbox.isolation_diagnostics', return_value={'platform':'PASS','bubblewrap':'MISSING','python':'PASS','runtime_libs':'PASS','libseccomp':'PASS'}):
   r=CandidateSandbox(enabled=True)._execute('print(1)', CandidateSandbox()._limits)
  self.assertEqual((r.status,r.failure_stage,r.failure_code),('UNAVAILABLE','runtime','BWRAP_MISSING'))
 def test_missing_seccomp_is_specific(self):
  with patch('bountyops_sandbox._runtime', return_value=('x','y')), patch('bountyops_sandbox._filter', side_effect=RuntimeError), patch('bountyops_sandbox.isolation_diagnostics', return_value={'platform':'PASS','bubblewrap':'PASS','python':'PASS','runtime_libs':'PASS','libseccomp':'MISSING'}):
   r=CandidateSandbox(enabled=True)._execute('print(1)', CandidateSandbox()._limits)
  self.assertEqual(r.failure_code,'LIBSECCOMP_MISSING')
 def test_policy_error_is_specific(self):
  with patch('bountyops_sandbox._runtime', return_value=('x','y')), patch('bountyops_sandbox._filter', side_effect=RuntimeError), patch('bountyops_sandbox.isolation_diagnostics', return_value={'platform':'PASS','bubblewrap':'PASS','python':'PASS','runtime_libs':'PASS','libseccomp':'PASS'}):
   r=CandidateSandbox(enabled=True)._execute('print(1)', CandidateSandbox()._limits)
  self.assertEqual(r.failure_code,'SECCOMP_POLICY_ERROR')
 def test_probe_preserves_unavailable_reason(self):
  x=SandboxResult('UNAVAILABLE', failure_stage='runtime', failure_code='BWRAP_MISSING')
  with patch.object(CandidateSandbox,'_execute',return_value=x): r=CandidateSandbox(enabled=True).probe()
  self.assertEqual(r.failure_code,'BWRAP_MISSING')
 def test_failed_probe_becomes_categorical(self):
  x=SandboxResult('FAILED',stderr=b'safe',source_sha256='a'*64)
  with patch.object(CandidateSandbox,'_execute',return_value=x): r=CandidateSandbox(enabled=True).probe()
  self.assertEqual((r.status,r.failure_stage,r.failure_code),('UNAVAILABLE','probe','PROBE_ASSERTION_FAILED'))
 def test_disabled_still_blocked(self): self.assertEqual(CandidateSandbox().probe().status,'BLOCKED')
 def test_report_never_authorizes_release(self):
  with patch('bountyops_isolation_diagnostics.CandidateSandbox.probe',return_value=SandboxResult('UNAVAILABLE',failure_stage='runtime',failure_code='BWRAP_MISSING')), patch('bountyops_isolation_diagnostics.isolation_diagnostics',return_value={'platform':'PASS','bubblewrap':'MISSING','python':'PASS','runtime_libs':'PASS','libseccomp':'PASS'}): d=report()
  self.assertFalse(d['release_authorized']); self.assertEqual(d['failure_code'],'BWRAP_MISSING')
 def test_report_json_serializable(self):
  json.dumps(report())
 def test_failure_does_not_expose_exception_text(self):
  secret='TOP_SECRET_X';
  with patch('bountyops_sandbox._runtime',side_effect=RuntimeError(secret)), patch('bountyops_sandbox.isolation_diagnostics',return_value={'platform':'FAIL','bubblewrap':'MISSING','python':'MISSING','runtime_libs':'MISSING','libseccomp':'MISSING'}): r=CandidateSandbox(enabled=True)._execute('print(1)',CandidateSandbox()._limits)
  self.assertNotIn(secret, repr(r))

if __name__=='__main__': unittest.main()
