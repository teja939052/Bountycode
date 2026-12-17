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
