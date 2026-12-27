"""Audit draft diagnostic routes against the existing cognitive protocol.

No learner data, database changes, publication, or invented review approvals.
The runtime requires 2 diagnostic families, 1 intervention and 2 retest
families. Delayed retention must not be consumed as an immediate retest.
"""
from collections import Counter
import json

from app.data.discriminating_probes import MODELS, REPAIR_PROBES, RETENTION_PROBES
from app.services.skill_taxonomy import graph_skill_id


def audit():
    models = []
    prompts = Counter()
    identities = Counter()
    for code, model in sorted(MODELS.items()):
        repair = REPAIR_PROBES.get(code)
        retention = RETENTION_PROBES.get(code)
        probes = list(model.probes) + [p for p in (repair, retention) if p]
        errors = []
        skill = graph_skill_id(model.suggested_skill_id)
        if skill is None:
            errors.append("unmapped_skill")
        for p in probes:
            prompts[" ".join(p.prompt.casefold().split())] += 1
            identities[p.id] += 1
            options = [p.correct, p.misconception, p.other]
            if any(not isinstance(x, str) or not x.strip() for x in options) or len({x.strip().casefold() for x in options}) != 3:
                errors.append("invalid_options:" + p.id)
            if p.trust_status != "draft" or p.publication_status != "unpublished":
                errors.append("unexpected_release_state:" + p.id)
        purposes = Counter(p.purpose for p in probes)
        # Transfer is only a potential retest candidate; novelty needs review.
        deficits = {
            "diagnostic": max(0, 2 - purposes["diagnostic"]),
            "intervention": max(0, 1 - purposes["repair"]),
            "retest_candidates": max(0, 2 - purposes["transfer"]),
            "delayed_retention_candidates": max(0, 3 - purposes["retention"]),
        }
        models.append({"model_id": code, "skill_id": skill,
                       "draft_items": len(probes), "purposes": dict(purposes),
                       "minimum_candidate_deficits": deficits,
                       "errors": errors, "release_certified": False})
    return {"models": models, "model_count": len(models),
            "draft_items": sum(m["draft_items"] for m in models),
            "duplicate_prompt_count": sum(n-1 for n in prompts.values() if n > 1),
            "duplicate_id_count": sum(n-1 for n in identities.values() if n > 1),
            "minimum_candidate_deficits": dict(sum(
                (Counter(m["minimum_candidate_deficits"]) for m in models), Counter())),
            "release_certified": False,
            "note": "Structural coverage is not family independence, review, calibration, or release."}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
