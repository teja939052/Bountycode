# Minimum foundation pilot — review packet

**Not approved for publication.** Automated answer audit: 12/12 programming outputs match; 3/3 company-pattern answer checks match (two arithmetic and one AI grammar review).

Source commit: `e5c584b63fca461d0d6af5a901b6708affdb60e0`. Foundation source Git blob: `1f3fc82d0a4c9ceb088ebc799368688e0128b0a3`. Company source Git blob: `9634964b04408a5e50b788d2592a314141b1fb60`. Review the exact questions in the referenced sources; any modification invalidates this packet.

## Programming candidates

| ID | Expected output | Independently computed | Intended use | Family |
|---|---|---|---|---|
| bc-launch-vars-practice-reassign | 9 | 9 | Guided practice | guided-reassign |
| bc-launch-vars-practice-copy | 6 | 6 | Guided practice | guided-copy |
| bc-launch-vars-check-literal | 14 | 14 | Reserved independent | literal-expression |
| bc-launch-vars-check-target | 2 2 | 2 2 | Reserved independent | assignment-direction |
| bc-launch-vars-check-update | 9 | 9 | Reserved independent | sequential-update |
| bc-launch-vars-check-dependent | 14 7 | 14 7 | Reserved independent | dependency-trace |
| bc-launch-vars-check-swap | 9 4 | 9 4 | Reserved independent | temporary-swap |
| bc-launch-vars-check-independent | 7 8 7 | 7 8 7 | Reserved independent | independent-bindings |
| bc-launch-vars-check-lost-value | 5 5 | 5 5 | Reserved independent | overwritten-original |
| bc-launch-vars-check-accumulator | 7 | 7 | Reserved independent | running-total |
| bc-launch-vars-check-retest | -9 | -9 | Reserved independent | swap-application |
| bc-launch-vars-check-delayed | 11 2 | 11 2 | Reserved independent | updated-source |

The lost-value item includes an authored misconception mapping for a swap without a temporary variable. The retest targets that misconception in a different family. Confirm the distractor mapping and retest validity in actual review. Other items do not automatically establish targeted repair.

## Company-pattern candidates

| ID | Answer | Method |
|---|---|---|
| QA-451 | 1200 | Arithmetic recomputation |
| LR-351 | 9360 | Arithmetic recomputation |
| VA-201 | communicating | AI grammar review: parallel gerunds |

## Release checklist for a named human reviewer

- Read the full source prompt, answer, explanations, hints and candidate bindings.
- Confirm independent question families, correct skill, difficulty, time and provenance.
- Confirm company items are topic-pattern questions, not claims of verbatim employer questions.
- Review actual learner-facing lesson content separately; this packet contains no lesson approvals.
- For each approved item, use the existing `python -m scripts.question_release inspect BANK QUESTION_ID` operator workflow to obtain the canonical item SHA256, then register, transition with documented evidence and publish. Do not bulk-promote.

No reviewer name, approval, trust transition, publication or production database write has been supplied by this audit.
