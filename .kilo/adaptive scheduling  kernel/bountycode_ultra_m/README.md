# Ultra M — release engineering candidate
Python 3.10+ standard library. Run `python -m unittest discover -s tests -v`.
Run `python audit.py --repo /path/to/Bountycode --commit FULL_40_CHAR_GIT_SHA --evidence release-evidence.json > audit.json`. A blocked audit exits 1. No files in the target repository are written. The bundled upstream archives preserve H, I, J, K and L; the overlay checks only backend/ and frontend/ entries, not standalone previews, root content, migrations or deployment configuration. Resolve conflicting paths manually; do not blindly overlay. Verify the actual git SHA independently. Example audit uses an empty target and dummy commit, not live repository evidence.

Evidence format: each gate maps to {"status":"PASS","commit":"<full SHA>","artifact":"relative/path/to/test-output","sha256":"<SHA256>"}. A valid digest proves file integrity, not correctness or authenticity of test claims. Manual reviewer must inspect evidence. Empty evidence blocks all gates. Never fabricate evidence.

Payment intake validates raw-body HMAC and records a digest for host-owned idempotency; event ID header is not authenticated by the body signature. Host must reconcile provider objects and use transactional unique constraints for event IDs and business effects; never grant access from signature alone. No payment requests are sent.

Outstanding: production API registration, actual database migration and RLS tests, canonical scheduler/evidence/reward integration, verified content and company attribution, secure remote compiler, payment lifecycle, live tutor, frontend integration and browser/load tests, backup/restore and deployment. This is not production-ready. No repo changes made.
