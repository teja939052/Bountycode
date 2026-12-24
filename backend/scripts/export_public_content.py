"""Pack explicitly approved free formative content into immutable JSON objects.

Run from backend: python -m scripts.export_public_content --output ../frontend/public/content
Output directory must not exist. Review the generated directory before deploying.
No database writes; question releases are checked against live metadata only at export.
The public approval manifest must independently authorize public distribution.
"""
import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.public_content_catalog import build_catalog

ROOT = Path(__file__).resolve().parents[1]
APPROVALS = ROOT / "app/data/releases/public_content_approvals.json"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$")
MAX_BYTES = 256 * 1024
MAX_ITEMS = 14000

def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()

def approved_rows(doc):
    if not isinstance(doc, dict) or doc.get("schema_version") != 1 or not isinstance(doc.get("approvals"), list):
        raise ValueError("Invalid public approval manifest")
    result = {}
    for row in doc["approvals"]:
        if not isinstance(row, dict) or row.get("kind") not in ("lesson", "question") or not isinstance(row.get("id"), str) or not ID.fullmatch(row["id"]):
            raise ValueError("Invalid public content identity")
        if row.get("distribution") != "FREE_PUBLIC_FORMATIVE" or row.get("decision") != "APPROVED":
            raise ValueError("Explicit free public approval required")
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in ("reviewer", "reviewed_at", "review_evidence", "version")):
            raise ValueError("Missing review evidence")
        if not isinstance(row.get("source_sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", row["source_sha256"]):
            raise ValueError("Exact source hash required")
        if "neutral_sequence_approved" in row and (
                row["kind"] != "question" or type(row["neutral_sequence_approved"]) is not bool):
            raise ValueError("Invalid neutral sequence approval")
        key = (row["kind"], row["id"])
        if key in result:
            raise ValueError("Duplicate public approval")
        result[key] = row
    if len(result) > MAX_ITEMS:
        raise ValueError("Public content file budget exceeded")
    return result

def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing public text")
    return value

def strings(value):
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
        raise ValueError("Invalid public string list")
    return value

def project_lesson(raw, slug):
    """Initial narrow Cresnel teaching schema only. No grading tasks in CDN."""
    if raw.get("authoring_schema") != "cresnel-canonical-v1":
        raise ValueError("Unsupported public lesson schema")
    steps = []
    for step in raw["steps"]:
        phase = step.get("cresnel_phase")
        if phase not in ("feel","discover","predict","build","break","transfer","return"):
            raise ValueError("Unsupported scene")
        out = {"phase": phase, "title": text(step["title"]), "narration": text(step["content"])}
        if phase == "predict":
            out.update(prompt=text(step["prompt"]), options=strings(step["options"]))
        if phase == "discover" and isinstance(step.get("code"), str):
            out.update(code=step["code"], language=text(step["language"]))
        if phase == "build" and step.get("cresnel_lab") is True:
            out["visual_lab"] = True
        steps.append(out)
    if [s["phase"] for s in steps] != ["feel","discover","predict","build","break","transfer","return"]:
        raise ValueError("Invalid scene order")
    return {"kind":"lesson","id":slug,"version":str(raw["content_version"]),
            "title":text(raw["title"]),"objective":text(raw["description"]),
            "skill_id":text(raw["skill_id"]),"theme":text(raw["cresnel_theme"]),"scenes":steps,
            "mode":"public_formative_read_only"}

def project_question(raw, resolved, row):
    """Reviewed formative statement projection; never export grading material."""
    if raw.get("assessment_only") is not False or any(k in raw for k in ("cognitive_protocol","cognitive_check")):
        raise ValueError("Reserved, protocol or ambiguous item")
    format_ = resolved.get("format")
    if format_ not in {"single", "code"}:
        raise ValueError("Only reviewed single-choice and coding statements supported")
    item = {"kind":"question","id":text(resolved["id"]),"version":text(resolved["version"]),
            "title":text(resolved.get("title") or resolved["question"]),
            "skill_id":text(resolved["skill_id"]),"prompt":text(resolved["question"]),
            "difficulty":text(resolved["difficulty"]),
            "mode":"public_formative_read_only"}
    # Only independently reviewed, neutral public visuals may travel with a statement.
    # The exact source approval binds the whole source; hints and solutions stay private.
    from app.services.practice_visuals import practice_visuals, validate_visual_bundle
    if format_ == "single":
        item["options"] = strings(resolved["options"])
        visuals = practice_visuals(resolved, hints_used=0, answered=False)
    else:
        # A distinct wire discriminator prevents the MCQ encounter from ever
        # treating this statement as a choice question. No starter code,
        # examples, tests, hints, solution or execution contract is exported.
        if resolved.get("trust_status") != "TRUSTED" or resolved.get("serving_status") != "PUBLISHED":
            raise ValueError("Coding release must be trusted and published")
        item["format"] = "code"
        visuals = validate_visual_bundle(resolved)
    if visuals is not None:
        # Existing public approvals only cover the legacy first-frame projection.
        # Full neutral pages/geometry require an explicit independent opt-in.
        item["neutral"] = {k:v for k,v in visuals["neutral"].items() if k!="visual"}
        if row.get("neutral_sequence_approved") is True:
            item["neutral_sequence"] = visuals.get("neutral_sequence") or [visuals["neutral"]]
    elif row.get("neutral_sequence_approved") is True:
        raise ValueError("Approved neutral sequence is not available in reviewed source")
    return item

def validate_binding(row, version, digest):
    if row["version"] != str(version) or row["source_sha256"] != digest:
        raise ValueError("Stale public approval: " + row["id"])

def validate_projection(item):
    """Enforce the public DTO boundary again at the filesystem sink.

    Even a future exporter or a direct pack() caller cannot add private
    grading fields, hidden tests or protocol metadata to a public object.
    This validates shape, not human approval or semantic spoiler freedom.
    """
    if not isinstance(item, dict):
        raise ValueError("Invalid public projection")
    common = {"kind", "id", "version", "title", "skill_id", "mode"}
    kind = item.get("kind")
    if kind == "question":
        is_code = item.get("format") == "code"
        expected = common | {"prompt", "difficulty"} | ({"format"} if is_code else {"options"})
        if not expected <= set(item) <= expected | {"neutral", "neutral_sequence"}:
            raise ValueError("Unexpected public question fields")
        text(item["prompt"])
        if not is_code:
            options = strings(item["options"])
            if not 2 <= len(options) <= 6 or any(not x.strip() for x in options):
                raise ValueError("Invalid public options")
        if item["difficulty"] not in {"easy", "medium", "hard", "beginner", "intermediate", "advanced", "expert"}:
            raise ValueError("Invalid public difficulty")
        if "neutral" in item:
            from app.services.practice_visuals import frame
            if frame(item["neutral"]) is None or set(item["neutral"])!={"layout","cells","caption"}:
                raise ValueError("Invalid public neutral visual")
        if "neutral_sequence" in item:
            from app.services.practice_visuals import sequence
            pages = sequence(item["neutral_sequence"], limit=16)
            if (pages is None or "neutral" not in item or
                    {k:v for k,v in pages[0].items() if k!="visual"} != item["neutral"]):
                raise ValueError("Invalid or inconsistent public neutral sequence")
    elif kind == "lesson":
        if set(item) != common | {"objective", "theme", "scenes"}:
            raise ValueError("Unexpected public lesson fields")
        text(item["objective"])
        text(item["theme"])
        scenes = item["scenes"]
        phases = ("feel", "discover", "predict", "build", "break", "transfer", "return")
        if not isinstance(scenes, list) or len(scenes) != len(phases):
            raise ValueError("Invalid public scene count")
        for phase, scene in zip(phases, scenes):
            if not isinstance(scene, dict) or scene.get("phase") != phase:
                raise ValueError("Invalid public scene order")
            required = {"phase", "title", "narration"}
            allowed = required | ({"prompt", "options"} if phase == "predict" else
                        {"code", "language"} if phase == "discover" else
                        {"visual_lab"} if phase == "build" else set())
            if not required <= set(scene) <= allowed:
                raise ValueError("Unexpected public scene fields")
            text(scene["title"])
            text(scene["narration"])
            if phase == "predict":
                text(scene.get("prompt"))
                opts = strings(scene.get("options"))
                if not 2 <= len(opts) <= 6 or any(not x.strip() for x in opts):
                    raise ValueError("Invalid public prediction options")
            if "code" in scene or "language" in scene:
                text(scene.get("code"))
                text(scene.get("language"))
            if "visual_lab" in scene and scene["visual_lab"] is not True:
                raise ValueError("Invalid public visual binding")
    else:
        raise ValueError("Invalid public kind")
    for key in common:
        text(item.get(key))
    if not ID.fullmatch(item["skill_id"]) or len(item["version"]) > 200:
        raise ValueError("Invalid public skill or version")
    if item["mode"] != "public_formative_read_only" or not ID.fullmatch(item["id"]):
        raise ValueError("Invalid public identity")


def pack(items, output, *, topic_index=None):
    """Pure packaging. Caller supplies reviewed public projections only."""
    if len(items) > MAX_ITEMS or output.exists():
        raise ValueError("Output must be new and within file budget")
    for item in items:
        validate_projection(item)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"content"
        stage.mkdir()
        objects = stage/"objects"
        objects.mkdir()
        shards = {}
        catalog_entries = []
        seen = set()
        def put(value):
            raw = encode(value)
            if len(raw) > MAX_BYTES:
                raise ValueError("Content object too large")
            digest = hash_bytes(raw)
            (objects/(digest+".json")).write_bytes(raw)
            return digest
        for item in sorted(items,key=lambda x:(x["kind"],x["id"])):
            kind, identity = item["kind"],item["id"]
            if kind not in ("lesson","question") or not ID.fullmatch(identity) or item.get("mode")!="public_formative_read_only" or (kind,identity) in seen:
                raise ValueError("Invalid or duplicate public object")
            seen.add((kind,identity))
            shard = kind + "-" + hash_bytes(identity.encode("utf-8"))[:2]
            entry = {"id":identity,"version":item["version"],"title":item["title"].strip()[:200],"skill_id":item["skill_id"],"hash":put(item)}
            shards.setdefault(shard,[]).append(entry)
            catalog_entries.append({"kind":kind, **entry})
        manifest = {"schema":1,"shards":{k:put({"schema":1,"entries":v}) for k,v in sorted(shards.items())},"count":len(items)}
        manifest["catalog"] = build_catalog(catalog_entries, put)
        manifest_raw = encode(manifest)
        if len(manifest_raw) > MAX_BYTES:
            raise ValueError("Manifest too large")
        (stage/"manifest.json").write_bytes(manifest_raw)
        if topic_index is not None:
            # The same canonical taxonomy used by Today must accompany every CDN build.
            from scripts.export_topic_index import build_index
            if topic_index != build_index():
                raise ValueError("Public topic index differs from canonical taxonomy")
            topic_raw = encode(topic_index)
            if len(topic_raw) > MAX_BYTES:
                raise ValueError("Topic index exceeds content budget")
            (stage/"topics.json").write_bytes(topic_raw)
        # Cloudflare Pages Free has a 20,000-file site budget. Keep headroom
        # for application bundles and other public assets.
        if sum(1 for path in stage.rglob("*") if path.is_file()) > 18000:
            raise ValueError("Public content exceeds reserved Pages file budget")
        stage.rename(output)
    return manifest

async def collect(rows):
    from app.content.curriculum.registry import get_lesson_dict
    from app.content.lesson_access import lesson_available
    from app.content.lesson_release import lesson_digest
    items = []
    for (kind,slug),row in rows.items():
        if kind != "lesson":
            continue
        raw = get_lesson_dict(slug)
        if not lesson_available(raw,slug,preview=False) or raw.get("review_state")!="human_reviewed":
            raise ValueError("Unreleased lesson: "+slug)
        validate_binding(row,raw["content_version"],lesson_digest(raw))
        items.append(project_lesson(raw,slug))
    wanted = {slug:row for (kind,slug),row in rows.items() if kind=="question"}
    if wanted:
        from sqlalchemy import select
        from app.database import get_session_factory
        from app.models.content import QuestionMetadata
        from app.services.question_store import get_source_question
        from app.services.question_release import digest, resolve_release
        from app.services.skill_taxonomy import is_canonical
        async with get_session_factory()() as session:
            for start in range(0,len(wanted),500):
                ids=list(wanted)[start:start+500]
                records=(await session.execute(select(QuestionMetadata).where(QuestionMetadata.question_id.in_(ids)))).scalars().all()
                if len(records)!=len(ids):
                    raise ValueError("Missing question release metadata")
                for meta in records:
                    raw=get_source_question(meta.content_bank,meta.question_id)
                    if raw is None or not is_canonical(meta.canonical_skill_id):
                        raise ValueError("Invalid source question")
                    release=resolve_release(raw,{k:getattr(meta,k) for k in ("question_id","trust_status","serving_status","is_active","content_hash","content_version","canonical_skill_id","estimated_minutes")})
                    if release is None:
                        raise ValueError("Unreleased question: "+meta.question_id)
                    row=wanted[meta.question_id]
                    validate_binding(row,release["version"],digest(raw))
                    items.append(project_question(raw,release,row))
    return items

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    rows=approved_rows(json.loads(APPROVALS.read_text(encoding="utf-8")))
    items=asyncio.run(collect(rows)) if rows else []
    from scripts.export_topic_index import build_index
    print(json.dumps(pack(items,args.output,topic_index=build_index())))

if __name__=="__main__":
    main()
