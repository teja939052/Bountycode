import hashlib
import unittest

from bountyops_check_catalog import (
    CatalogError, CheckDefinition, EvidenceError, EvidenceManifestAuthority,
    ManifestError, TrustedCheckCatalog,
)


COMMIT = "a" * 40
RECEIPT = "b" * 64
CANDIDATE = "d" * 64
DETAIL = "c" * 64


class TrustedCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = TrustedCheckCatalog()
        self.authority = EvidenceManifestAuthority(self.catalog, b"k" * 32)
        self.manifest = self.catalog.manifest(
            commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT,
        )
        self.results = [
            {"check_id": "static.python.ast", "status": "PASS", "detail_sha256": DETAIL},
            {"check_id": "static.ecma.lex", "status": "PASS", "detail_sha256": DETAIL},
            {"check_id": "static.css.lex", "status": "PASS", "detail_sha256": DETAIL},
            {"check_id": "behavior.python.tests", "status": "UNSUPPORTED", "detail_sha256": DETAIL},
            {"check_id": "behavior.web.tests", "status": "BLOCKED", "detail_sha256": DETAIL},
        ]

    def test_catalog_digest_is_deterministic(self):
        self.assertEqual(TrustedCheckCatalog().sha256, self.catalog.sha256)

    def test_catalog_order_does_not_change_digest(self):
        checks = list(reversed([
            CheckDefinition("x.check.one", "1", "adapter-one", "static"),
            CheckDefinition("x.check.two", "1", "adapter-two", "static"),
        ]))
        other = TrustedCheckCatalog(checks)
        same = TrustedCheckCatalog(list(reversed(checks)))
        self.assertEqual(other.sha256, same.sha256)

    def test_duplicate_catalog_ids_rejected(self):
        item = CheckDefinition("x.check.one", "1", "adapter-one", "static")
        with self.assertRaises(CatalogError):
            TrustedCheckCatalog([item, item])

    def test_invalid_catalog_definition_rejected(self):
        with self.assertRaises(CatalogError):
            TrustedCheckCatalog([CheckDefinition("BAD", "1", "adapter-one", "static")])

    def test_manifest_validates(self):
        self.assertEqual(
            self.catalog.validate_manifest(self.manifest, commit=COMMIT,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256=RECEIPT),
            self.catalog.check_ids,
        )

    def test_manifest_wrong_commit_rejected(self):
        with self.assertRaises(ManifestError):
            self.catalog.validate_manifest(self.manifest, commit="d" * 40,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256=RECEIPT)

    def test_manifest_wrong_receipt_rejected(self):
        with self.assertRaises(ManifestError):
            self.catalog.validate_manifest(self.manifest, commit=COMMIT,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256="e" * 64)

    def test_manifest_wrong_candidate_rejected(self):
        with self.assertRaises(ManifestError):
            self.catalog.validate_manifest(self.manifest, commit=COMMIT,
                                           candidate_sha256="e" * 64,
                                           receipt_sha256=RECEIPT)

    def test_manifest_wrong_catalog_rejected(self):
        altered = dict(self.manifest, catalog_sha256="f" * 64)
        with self.assertRaises(ManifestError):
            self.catalog.validate_manifest(altered, commit=COMMIT,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256=RECEIPT)

    def test_manifest_duplicate_checks_rejected(self):
        altered = dict(self.manifest, required_checks=["static.python.ast"] * 2)
        with self.assertRaises(ManifestError):
            self.catalog.validate_manifest(altered, commit=COMMIT,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256=RECEIPT)

    def test_manifest_unknown_check_rejected(self):
        altered = dict(self.manifest, required_checks=["unknown.check"])
        with self.assertRaises(CatalogError):
            self.catalog.validate_manifest(altered, commit=COMMIT,
                                           candidate_sha256=CANDIDATE,
                                           receipt_sha256=RECEIPT)

    def test_subset_manifest_rejected_even_when_checks_enabled(self):
        with self.assertRaises(ManifestError):
            self.catalog.manifest(
                commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT,
                required_checks=["static.python.ast"],
            )

    def test_complete_pass_evidence_evaluates(self):
        bundle = self.authority.issue(
            self.manifest, self.results, commit=COMMIT,
            candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT
        )
        self.assertEqual(
            self.authority.evaluate(bundle, self.manifest, commit=COMMIT,
                                    candidate_sha256=CANDIDATE,
                                    receipt_sha256=RECEIPT),
            "BLOCKED",
        )
        self.assertFalse(bundle.release_authorized)

    def test_failed_check_blocks(self):
        results = [dict(x) for x in self.results]
        results[0]["status"] = "FAIL"
        bundle = self.authority.issue(self.manifest, results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        self.assertEqual(
            self.authority.evaluate(bundle, self.manifest, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT),
            "BLOCKED",
        )

    def test_skipped_check_blocks(self):
        results = [dict(x) for x in self.results]
        results[0]["status"] = "SKIPPED"
        bundle = self.authority.issue(self.manifest, results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        self.assertEqual(bundle.status, "BLOCKED")

    def test_missing_result_rejected(self):
        with self.assertRaises(EvidenceError):
            self.authority.issue(self.manifest, self.results[:1], commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)

    def test_duplicate_result_rejected(self):
        with self.assertRaises(EvidenceError):
            self.authority.issue(
                self.manifest, self.results + [self.results[0]],
                commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT,
            )

    def test_unexpected_result_rejected(self):
        results = self.results + [{
            "check_id": "static.css.lex", "status": "PASS", "detail_sha256": DETAIL,
        }]
        with self.assertRaises(EvidenceError):
            self.authority.issue(self.manifest, results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)

    def test_invalid_status_rejected(self):
        results = [dict(x) for x in self.results]
        results[0]["status"] = "MAYBE"
        with self.assertRaises(EvidenceError):
            self.authority.issue(self.manifest, results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)

    def test_malformed_detail_digest_rejected(self):
        results = [dict(x) for x in self.results]
        results[0]["detail_sha256"] = "not-a-hash"
        with self.assertRaises(EvidenceError):
            self.authority.issue(self.manifest, results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)

    def test_wrong_key_blocks_evaluation(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        other = EvidenceManifestAuthority(self.catalog, b"z" * 32)
        self.assertEqual(
            other.evaluate(bundle, self.manifest, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT),
            "BLOCKED",
        )

    def test_report_tampering_blocks(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        altered = type(bundle)(bundle.report + b" ", bundle.mac, bundle.status)
        self.assertEqual(
            self.authority.evaluate(altered, self.manifest, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT),
            "BLOCKED",
        )

    def test_evidence_for_other_commit_blocks(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        self.assertEqual(
            self.authority.evaluate(bundle, self.manifest, commit="d" * 40, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT),
            "BLOCKED",
        )

    def test_evidence_for_other_receipt_blocks(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        self.assertEqual(
            self.authority.evaluate(bundle, self.manifest, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256="e" * 64),
            "BLOCKED",
        )

    def test_evidence_for_other_candidate_blocks(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT,
                                      candidate_sha256=CANDIDATE,
                                      receipt_sha256=RECEIPT)
        self.assertEqual(
            self.authority.evaluate(bundle, self.manifest, commit=COMMIT,
                                    candidate_sha256="e" * 64,
                                    receipt_sha256=RECEIPT),
            "BLOCKED",
        )

    def test_bundle_cannot_claim_release_authorization(self):
        bundle = self.authority.issue(self.manifest, self.results, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT)
        altered = type(bundle)(bundle.report, bundle.mac, bundle.status, True)
        self.assertEqual(
            self.authority.evaluate(altered, self.manifest, commit=COMMIT, candidate_sha256=CANDIDATE, receipt_sha256=RECEIPT),
            "BLOCKED",
        )


if __name__ == "__main__":
    unittest.main()
