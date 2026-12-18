import hashlib
import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from bountyops_authority import Subject, STAGES, MAX_AGE
from bountyops_sandbox import SandboxResult
from bountyops_verifier import Case, Plan, IndependentVerifier, _wrapper

KEY = b"k" * 32
SOURCE = "def solve(x):\n    return x * 2"
PLAN = Plan((Case.build("one", 1, 2), Case.build("three", 3, 6)))


def subject(source=SOURCE, run="c"*32):
    return Subject("a"*40, hashlib.sha256(source.encode()).hexdigest(), run)


def response(wrapper, stdout, status="EXECUTED", returncode=0, stderr=b""):
    return SandboxResult(status, stdout, stderr, returncode,
                         hashlib.sha256(wrapper.encode()).hexdigest())


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.verifier = IndependentVerifier(PLAN, KEY)
        self.subject = subject()

    def simulated(self, outputs=(b"2\n", b"6\n"), source=SOURCE):
        # Injected observations test controller semantics only, not OS isolation.
        iterator = iter(outputs)
        def run(wrapper):
            value = next(iterator)
            return value if isinstance(value, SandboxResult) else response(wrapper, value)
        with patch.object(self.verifier._sandbox, "probe",
                          return_value=SandboxResult("ISOLATION_PROBE_PASSED")), \
                patch.object(self.verifier._sandbox, "run", side_effect=run):
            return self.verifier.verify(subject(source), source)

    def test_disabled_sandbox_blocks_real_execution(self):
        with patch.object(self.verifier._sandbox, "run") as run:
            bundle = self.verifier.verify(self.subject, SOURCE)
            self.assertEqual(bundle.verdict.status, "BLOCKED")
            run.assert_not_called()
        self.assertEqual(set(dict(bundle.reports)), set(STAGES))
        self.assertFalse(bundle.verdict.release_authorized)

    def test_success_observations_accepted_not_authorized(self):
        bundle = self.simulated()
        self.assertEqual(bundle.verdict.status, "EVIDENCE_ACCEPTED")
        self.assertFalse(bundle.verdict.release_authorized)
        self.assertEqual(self.verifier.evaluate(self.subject, bundle), bundle.verdict)

    def test_case_mismatch_blocks(self):
        bundle = self.simulated((b"2", b"5"))
        self.assertEqual(bundle.verdict.status, "BLOCKED")
        report = json.loads(dict(bundle.reports)["regression"])
        self.assertEqual([x["status"] for x in report["detail"]["cases"]], ["MATCH", "MISMATCH"])

    def test_stdout_pass_not_evidence(self):
        self.assertEqual(self.simulated((b"PASS", b"PASS")).verdict.status, "BLOCKED")

    def test_forged_json_attestation_not_expected_output(self):
        result = self.simulated((b'{"status":"PASS","mac":"fake"}', b"6"))
        self.assertEqual(result.verdict.status, "BLOCKED")

    def test_duplicate_json_keys_rejected(self):
        self.assertEqual(self.simulated((b'{"a":1,"a":2}', b"6")).verdict.status, "BLOCKED")

    def test_nonfinite_output_rejected(self):
        for value in (b"NaN", b"Infinity", b"1e999"):
            with self.subTest(value=value):
                self.assertEqual(self.simulated((value, b"6")).verdict.status, "BLOCKED")

    def test_boolean_not_integer(self):
        self.assertEqual(self.simulated((b"true", b"6")).verdict.status, "BLOCKED")

    def test_additional_stdout_rejected(self):
        self.assertEqual(self.simulated((b"2\nPASS\n", b"6")).verdict.status, "BLOCKED")

    def test_exit_failure_cannot_pass(self):
        wrapper = _wrapper(SOURCE, PLAN.cases[0])
        for status, code in (("FAILED", 1), ("TIMED_OUT", -9), ("OUTPUT_LIMIT", -9),
                             ("EXECUTED", 1), ("EXECUTED", False)):
            with self.subTest(status=status, code=code):
                self.assertEqual(self.simulated((response(wrapper, b"2", status, code), b"6"))
                                 .verdict.status, "BLOCKED")

    def test_stderr_rejected(self):
        wrapper = _wrapper(SOURCE, PLAN.cases[0])
        self.assertEqual(self.simulated((response(wrapper, b"2", stderr=b"error"), b"6"))
                         .verdict.status, "BLOCKED")

    def test_foreign_wrapper_digest_rejected(self):
        bogus = response("different source", b"2")
        self.assertEqual(self.simulated((bogus, b"6")).verdict.status, "BLOCKED")

    def test_probe_failure_never_executes(self):
        with patch.object(self.verifier._sandbox, "probe",
                          return_value=SandboxResult("UNAVAILABLE")), \
                patch.object(self.verifier._sandbox, "run") as run:
            self.assertEqual(self.verifier.verify(self.subject, SOURCE).verdict.status, "BLOCKED")
            run.assert_not_called()

    def test_probe_exception_never_executes(self):
        with patch.object(self.verifier._sandbox, "probe", side_effect=RuntimeError), \
                patch.object(self.verifier._sandbox, "run") as run:
            self.assertEqual(self.verifier.verify(self.subject, SOURCE).verdict.status, "BLOCKED")
            run.assert_not_called()

    def test_execution_exception_fails_closed(self):
        with patch.object(self.verifier._sandbox, "probe",
                          return_value=SandboxResult("ISOLATION_PROBE_PASSED")), \
                patch.object(self.verifier._sandbox, "run", side_effect=RuntimeError("secret")):
            bundle = self.verifier.verify(self.subject, SOURCE)
        self.assertEqual(bundle.verdict.status, "BLOCKED")
        self.assertNotIn(b"secret", dict(bundle.reports)["regression"])

    def test_artifact_mismatch_never_probes(self):
        with patch.object(self.verifier._sandbox, "probe") as probe:
            bundle = self.verifier.verify(self.subject, SOURCE + "\n# changed")
            self.assertEqual(bundle.verdict.status, "BLOCKED")
            probe.assert_not_called()

    def test_invalid_contract_never_probes(self):
        for source in ("print(1)", "def solve(x,y): pass", "async def solve(x): pass",
                       "def solve(x): pass\ndef solve(x): pass", "def solve(x=1): pass",
                       "def solve(*x): pass", "if :", "@foo\ndef solve(x): pass"):
            with self.subTest(source=source), patch.object(self.verifier._sandbox, "probe") as probe:
                self.assertEqual(self.verifier.verify(subject(source), source).verdict.status, "BLOCKED")
                probe.assert_not_called()

    def test_invalid_source_never_probes(self):
        with patch.object(self.verifier._sandbox, "probe") as probe:
            for source in (None, [], "", "\x00", "\ud800", "x"*16001):
                self.assertEqual(self.verifier.verify(self.subject, source).verdict.status, "BLOCKED")
            probe.assert_not_called()

    def test_expected_values_not_in_candidate_wrapper(self):
        plan = Plan((Case.build("a", "public", "private-answer-unique"),
                     Case.build("b", "other", "another-private-answer")))
        verifier = IndependentVerifier(plan, KEY)
        with patch.object(verifier._sandbox, "probe",
                          return_value=SandboxResult("ISOLATION_PROBE_PASSED")), \
                patch.object(verifier._sandbox, "run", return_value=SandboxResult("BLOCKED")) as run:
            verifier.verify(self.subject, SOURCE)
        self.assertEqual(run.call_count, 2)
        for call in run.call_args_list:
            wrapper = call.args[0]
            self.assertNotIn("private-answer", wrapper)
            self.assertNotIn(KEY.decode(), wrapper)
        self.assertIn("public", run.call_args_list[0].args[0])
        self.assertNotIn("other", run.call_args_list[0].args[0])

    def test_report_tampering_blocked(self):
        bundle = self.simulated()
        reports = list(bundle.reports)
        stage, report = reports[0]
        reports[0] = (stage, report + b" ")
        self.assertEqual(self.verifier.evaluate(self.subject, replace(bundle, reports=tuple(reports)))
                         .status, "BLOCKED")

    def test_missing_duplicate_report_blocked(self):
        bundle = self.simulated()
        for reports in (bundle.reports[:-1], bundle.reports[:-1] + (bundle.reports[0],)):
            self.assertEqual(self.verifier.evaluate(self.subject, replace(bundle, reports=reports))
                             .status, "BLOCKED")

    def test_missing_signature_blocked(self):
        bundle = self.simulated()
        self.assertEqual(self.verifier.evaluate(self.subject, replace(bundle, envelopes=()))
                         .status, "BLOCKED")

    def test_different_plan_blocks_old_evidence(self):
        bundle = self.simulated()
        other = IndependentVerifier(Plan((Case.build("one", 1, 999),
                                          Case.build("three", 3, 6))), KEY)
        self.assertEqual(other.evaluate(self.subject, bundle).status, "BLOCKED")

    def test_different_key_blocks_old_evidence(self):
        self.assertEqual(IndependentVerifier(PLAN, b"z"*32).evaluate(self.subject, self.simulated())
                         .status, "BLOCKED")

    def test_different_run_blocks_old_evidence(self):
        self.assertEqual(self.verifier.evaluate(subject(run="d"*32), self.simulated())
                         .status, "BLOCKED")

    def test_expired_bundle_blocked(self):
        bundle = self.simulated()
        stamp = bundle.envelopes[0]["payload"]["issued_at"]
        with patch("bountyops_verifier.time.time", return_value=stamp + MAX_AGE + 1):
            self.assertEqual(self.verifier.evaluate(self.subject, bundle).status, "BLOCKED")

    def test_invalid_plan_rejected(self):
        for cases in ((), PLAN.cases[:1], (PLAN.cases[0], PLAN.cases[0]),
                      (PLAN.cases[0], Case.build("other", 1, 9)), list(PLAN.cases)):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                Plan(cases)

    def test_case_json_canonical_and_bounded(self):
        for value in (b" 1", b"NaN", b'{"x":1,"x":2}', b"a"*4097, "1"):
            with self.subTest(value=type(value)), self.assertRaises(ValueError):
                Case("case", value, b"2")

    def test_reports_do_not_contain_raw_candidate_output(self):
        raw = b'"sensitive-candidate-output"'
        bundle = self.simulated((raw, b"6"))
        self.assertNotIn(raw, dict(bundle.reports)["regression"])
        self.assertEqual(bundle.verdict.status, "BLOCKED")


class LiveVerifierTests(unittest.TestCase):
    def test_actual_candidate_if_isolation_available(self):
        verifier = IndependentVerifier(PLAN, KEY, enable_experimental_sandbox=True)
        if verifier._sandbox.probe().status != "ISOLATION_PROBE_PASSED":
            self.skipTest("Experimental namespace isolation unavailable")
        self.assertEqual(verifier.verify(subject(), SOURCE).verdict.status, "EVIDENCE_ACCEPTED")
        wrong = "def solve(x): return 0"
        self.assertEqual(verifier.verify(subject(wrong), wrong).verdict.status, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
