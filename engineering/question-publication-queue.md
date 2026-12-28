# Question publication queue

`question_publication_queue_v1.json` is the final hand-off artifact for the
10,000-question bank. It joins the versioned content-production, visual
correctness and compiler-certification evidence by `candidate_id`.

The queue is intentionally non-servable. It contains identity, source hashes,
evidence status and remediation codes only. It never emits question payloads,
answers, expected outputs or private tests, and it cannot change trust state.

The serving gate remains `TRUSTED` + `PUBLISHED` + current source hash in the
canonical question store. Every current candidate is still `UNVERIFIED` and
`QUARANTINED`; publication requires independent correctness evidence and human
review.
