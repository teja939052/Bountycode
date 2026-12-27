# Concepts 101–200: executable example verification

Status: implementation in progress; NOT a release approval.

The existing 100 authoring records now have 100 taxonomy candidates (all IDs exist in the current skill contract) and 100 worked-example source fixtures. The candidate mappings require canonical objective/lesson review, especially broad shared skills. Language-specific semantics must not be credited across languages automatically.

## Native worked examples

| Language | Count | Locally passed |
|---|---:|---:|
| C17 | 50 | 50 |
| C++17 | 20 | 20 |
| Python | 20 | 20 |
| Java | 10 | 10 |

Local environment: GCC/G++ 14.2.0, Python 3.13.5, javac 21.0.12.1. Each program compiled where appropriate and executed in a fresh temporary directory with its specified input. Expected stdout and process status matched; stderr empty. The local harness was reconstructed from the committed fixture data because direct checkout is blocked by GitHub DNS resolution. The deterministic FNV-1a 64-bit fingerprint of the source filenames, source text, ordinal, stdin, expected stdout and expected exit (sorted filenames; unit/record separators; newline between records) was checked against the fetched remote data: 5b1ef2e505c3d523, 18570 ASCII bytes. Fixture Git blob: 92b74b6942059774ddbec801de153664e89d9dee. This is a consistency check, not a cryptographic attestation.

The checked-in runner is available from repo root:

```sh
python backend/app/tools/verify_golden_examples.py
```

The runner itself and repository CI have not been executed from a full checkout; the equivalent isolated local harness passed 100/100. Run only reviewed repository examples, never untrusted student submissions; temporary directories are not a security sandbox.

## Remaining release gates

- Examples are fixed worked examples, not input-driven animations or independent assessments. Some show a safe positive path only; negative/edge variants remain needed.
- 100 candidate skill IDs are taxonomy-valid; zero final canonical lesson/assessment bindings approved.
- 0 new full interactive lesson implementations, 0 new browser-verified lessons, 0 new production-approved lessons.
- Need approved objective mappings, lesson integration, real GSAP visuals with adjustable state, code editor/BountyForge integration, private server evaluation, distinct question families, diagnosis/repair/retest, independent pedagogical review and full CI/mobile/desktop tests.
- No trust/publication change; no merge or deployment. Preserve the existing CT slice worklist separately.
