from scripts.audit_placement_coverage import summarize


def test_coverage_counts_and_no_private_payload():
    q = {"id": "q", "skill_id": "coding.variables", "correct_index": 2}
    a = {"id": "a", "skill_id": "coding.variables", "private": "secret"}
    report = summarize(["coding.variables", "coding.loops"],
                       [("lesson", "coding.variables"), ("lesson", "coding.variables")],
                       [q], [a], lambda _: {"family": "f"})
    assert report["totals"] == {"lessons": 1, "practice": 1, "reserved": 1,
                                "unmapped_reserved": 0}
    assert report["coverage"][0]["gaps"] == ["lessons", "practice", "reserved", "families"]
    assert report["coverage"][1]["gaps"] == []
    assert "secret" not in str(report) and "correct_index" not in str(report)


def test_duplicates_and_unknown_fail_closed():
    q = {"id": "dup", "skill_id": "s"}
    report = summarize(["s"], [], [q, {"id": "unknown", "skill_id": "bad"}, {}],
                       [q, {"id": "a", "skill_id": "s"}], lambda _: None)
    assert report["totals"]["practice"] == 0
    assert report["totals"]["reserved"] == 1
    assert report["totals"]["unmapped_reserved"] == 1
    assert report["issues"] == {"missing_question_id": 1, "duplicate_question_identity": 1,
                                "unknown_question_skill": 1}


def test_domain_inventory_requires_launchable_practice_and_distinct_repair_families():
    from scripts.audit_placement_coverage import domain_report
    skill = "coding.variables"
    practice = [{"id": "p", "skill_id": skill, "format": "single"}]
    reserved = [{"id": str(n), "skill_id": skill, "family": str(n)} for n in range(6)]
    summary = summarize([skill, "dsa.stack"], [("l", skill)], practice, reserved,
                        lambda item: {"family": item["family"]})
    protocol = [{"id": str(n), "skill_id": skill, "role": role,
                 "family": "f"+str(n), "discriminator": "copy"} for n, role in
                enumerate(("diagnostic", "diagnostic", "intervention", "retest", "retest"))]
    report = domain_report(summary, practice, protocol, lambda item: item)
    assert report["domains"]["coding"]["complete_inventory_path"] == 1
    assert report["domains"]["dsa"]["complete_inventory_path"] == 0
    protocol[-1]["family"] = protocol[0]["family"]
    assert domain_report(summary, practice, protocol, lambda item: item)["domains"]["coding"]["repair_path_covered"] == 0
    practice[0]["format"] = "coding"
    assert domain_report(summary, practice, protocol, lambda item: item)["domains"]["coding"]["launchable_practice_covered"] == 0


def test_domain_audit_tolerates_malformed_ids_and_finds_feasible_subset():
    from scripts.audit_placement_coverage import domain_report
    skill="coding.variables"
    summary=summarize([skill],[],[],[],lambda _:None)
    protocol=[{"id":str(n),"skill_id":skill,"role":role,"family":family,
               "discriminator":"copy"} for n,(role,family) in enumerate([
                   ("diagnostic","shared"),("diagnostic","a"),("diagnostic","b"),
                   ("intervention","shared"),("retest","c"),("retest","d")])]
    result=domain_report(summary,[{"id":[]},{"id":"x","skill_id":[]}],
                         protocol+[{"id":{}}],lambda x:x)
    assert result["domains"]["coding"]["repair_path_covered"]==1
