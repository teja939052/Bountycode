"""Public pack verification regressions; fixtures are synthetic, not approved content."""
import pytest

from scripts.export_public_content import pack
from scripts.verify_public_content_release import inventory, verify_items


def fixture_items():
    phases = ("feel", "discover", "predict", "build", "break", "transfer", "return")
    question = {"kind": "question", "id": "sample.q", "version": "1", "title": "Sample",
                "skill_id": "coding.variables", "mode": "public_formative_read_only",
                "prompt": "Which value is one?", "options": ["1", "2"], "difficulty": "easy"}
    lesson = {"kind": "lesson", "id": "sample.lesson", "version": "1", "title": "Sample",
              "skill_id": "coding.variables", "mode": "public_formative_read_only",
              "objective": "Learn", "theme": "iris",
              "scenes": [{"phase": p, "title": p, "narration": "Example"} for p in phases]}
    lesson["scenes"][2].update(prompt="Predict", options=["1", "2"])
    return [question, lesson]


def test_exact_pack_passes_without_authorizing_release(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    before = inventory(directory)
    report = verify_items(items, directory)
    assert report["status"] == "PASS"
    assert report["manifest_count"] == 2
    assert report["questions"] == report["lessons"] == 1
    assert report["release_authorized"] is False
    assert inventory(directory) == before


def test_empty_approved_pack_is_not_release_ready(tmp_path):
    directory = tmp_path / "content"
    pack([], directory)
    with pytest.raises(ValueError, match="Insufficient approved public content"):
        verify_items([], directory)


def test_floors_are_enforced(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    with pytest.raises(ValueError, match="Insufficient"):
        verify_items(items, directory, min_questions=2)
    with pytest.raises(ValueError, match="positive"):
        verify_items(items, directory, min_questions=0)


def test_deleted_object_fails(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    next((directory / "objects").glob("*.json")).unlink()
    with pytest.raises(ValueError, match="missing=1"):
        verify_items(items, directory)


def test_tampered_object_fails(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    next((directory / "objects").glob("*.json")).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid public object hash"):
        verify_items(items, directory)


def test_unapproved_extra_file_fails(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    (directory / "answers.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected public pack file"):
        verify_items(items, directory)


def test_stale_but_valid_pack_fails(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    items[0]["prompt"] = "New reviewed prompt"
    with pytest.raises(ValueError, match="differs from approved sources"):
        verify_items(items, directory)


def test_symlink_fails(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    link = directory / "objects" / "link.json"
    link.symlink_to(directory / "manifest.json")
    with pytest.raises(ValueError, match="Symlink"):
        verify_items(items, directory)


def test_insufficient_inventory_reports_safe_aggregate_gaps(tmp_path):
    from scripts.verify_public_content_release import InsufficientPublicContent
    with pytest.raises(InsufficientPublicContent) as exc:
        verify_items(fixture_items(), tmp_path / "missing", 10, 5)
    assert exc.value.report == {
        "status": "NOT_VERIFIED", "error_type": "InsufficientPublicContent",
        "stage": "resolved_approved_inventory", "questions": 1, "lessons": 1,
        "min_questions": 10, "min_lessons": 5,
        "missing_questions": 9, "missing_lessons": 4, "release_authorized": False,
    }


@pytest.mark.asyncio
async def test_empty_manifest_reports_blocker_without_database_access(tmp_path, monkeypatch):
    from unittest.mock import AsyncMock
    from scripts import verify_public_content_release as verifier
    manifest = tmp_path / "approvals.json"
    manifest.write_text('{"schema_version":1,"approvals":[]}', encoding="utf-8")
    monkeypatch.setattr(verifier, "APPROVALS", manifest)
    collect = AsyncMock()
    monkeypatch.setattr(verifier, "collect", collect)
    with pytest.raises(verifier.InsufficientPublicContent) as exc:
        await verifier.check(tmp_path / "content", 10, 5)
    assert exc.value.report["stage"] == "approval_manifest"
    assert exc.value.report["questions"] == exc.value.report["lessons"] == 0
    assert exc.value.report["missing_questions"] == 10
    assert exc.value.report["missing_lessons"] == 5
    collect.assert_not_awaited()


def test_verifies_actual_exporter_output_with_canonical_topics(tmp_path):
    from scripts.export_topic_index import build_index, write_index
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory, topic_index=build_index())
    report = verify_items(items, directory, require_topics=True)
    assert report["canonical_topic_index_verified"] is True
    assert report["files"] == len(inventory(directory))
    write_index(directory / "topics.json", build_index())
    assert verify_items(items, directory, require_topics=True)["status"] == "PASS"


def test_missing_or_stale_topics_fail_release_preflight(tmp_path):
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    with pytest.raises(ValueError, match="Missing or oversized canonical topic index"):
        verify_items(items, directory, require_topics=True)
    (directory / "topics.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Canonical topic index differs"):
        verify_items(items, directory)


def test_visual_coverage_gate_requires_valid_neutral_frames(tmp_path):
    from scripts.verify_public_content_release import InsufficientVisualCoverage
    items = fixture_items()
    directory = tmp_path / "content"
    pack(items, directory)
    assert verify_items(items, directory)["questions_without_neutral_visual"] == 1
    with pytest.raises(InsufficientVisualCoverage) as exc:
        verify_items(items, directory, min_visual_percent=100)
    assert exc.value.report["missing_visual_questions"] == 1
    assert exc.value.report["release_authorized"] is False
    items[0]["neutral"] = {"layout":"array", "caption":"Initial state",
                           "cells":[{"label":"0", "value":"1"}]}
    directory = tmp_path / "visual-content"
    pack(items, directory)
    assert verify_items(items, directory, min_visual_percent=100)["questions_with_neutral_visual"] == 1
    items[0]["neutral"]["cells"][0]["correct"] = True
    with pytest.raises(ValueError, match="Invalid public neutral visual"):
        verify_items(items, directory, min_visual_percent=100)


def test_partial_visual_coverage_rounds_up(tmp_path):
    from scripts.verify_public_content_release import InsufficientVisualCoverage
    items = fixture_items()
    items[0]["neutral"] = {"layout":"array", "caption":"Initial state",
                           "cells":[{"label":"0", "value":"1"}]}
    items.append({k:v for k,v in items[0].items() if k != "neutral"} | {"id":"sample.second"})
    directory = tmp_path / "content"
    pack(items, directory)
    assert verify_items(items, directory, min_visual_percent=50)["status"] == "PASS"
    with pytest.raises(InsufficientVisualCoverage) as exc:
        verify_items(items, directory, min_visual_percent=51)
    assert exc.value.report["missing_visual_questions"] == 1


def test_checked_in_topic_index_matches_canonical_taxonomy():
    import json
    from scripts.export_topic_index import DESTINATION, build_index
    assert json.loads(DESTINATION.read_text(encoding="utf-8")) == build_index()

@pytest.mark.parametrize("defect", [None, "changed", "cache", "race", "missing"])
def test_deployed_cdn_verification(tmp_path, defect):
    from scripts.verify_public_content_release import verify_cdn
    directory = tmp_path / "content"
    from scripts.export_topic_index import build_index
    pack(fixture_items(), directory, topic_index=build_index())
    manifest_calls = 0
    def fetch(url):
        nonlocal manifest_calls
        assert url.startswith("https://staging.example.invalid/content/")
        name = url.split("/content/", 1)[1]
        raw = (directory / name).read_bytes()
        policy = "public, max-age=31536000, immutable" if name.startswith("objects/") else "no-store"
        if name == "manifest.json":
            manifest_calls += 1
            if defect == "race" and manifest_calls == 2:
                raw += b" "
        if name.startswith("objects/"):
            if defect == "changed":
                raw += b" "
            if defect == "cache":
                policy = "no-cache"
            if defect == "missing":
                raise ValueError("CDN object is not JSON")
        return raw, policy
    if defect:
        with pytest.raises(ValueError, match="CDN"):
            verify_cdn(directory, "https://staging.example.invalid", fetch=fetch)
    else:
        assert verify_cdn(directory, "https://staging.example.invalid/", fetch=fetch)["status"] == "PASS"
        assert manifest_calls == 2


def test_cdn_origin_never_accepts_credentials_or_paths(tmp_path):
    from scripts.verify_public_content_release import verify_cdn
    for url in ("http://example.invalid", "https://u:p@example.invalid",
                "https://example.invalid/private", "https://example.invalid?q=1"):
        with pytest.raises(ValueError, match="HTTPS origin"):
            verify_cdn(tmp_path, url)
