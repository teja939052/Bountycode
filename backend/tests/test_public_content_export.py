import hashlib
import json
import pytest
from scripts.export_public_content import approved_rows, pack, project_lesson, project_question

def test_public_approval_is_explicit():
    assert approved_rows({"schema_version":1,"approvals":[]}) == {}
    with pytest.raises(ValueError):
        approved_rows({"schema_version":1,"approvals":[{"kind":"question","id":"x"}]})

def test_reserved_question_never_exports():
    for raw in ({},{"assessment_only":True},{"assessment_only":False,"cognitive_check":{}},{"assessment_only":False,"cognitive_protocol":{}}):
        with pytest.raises(ValueError):
            project_question(raw,{"format":"single"},{})

def test_hash_addressed_pack_and_no_overwrite(tmp_path):
    item={"kind":"lesson","id":"sample.01","version":"1","title":"Sample","skill_id":"coding.variables","mode":"public_formative_read_only","scenes":[]}
    output=tmp_path/"content"
    manifest=pack([item],output)
    assert manifest["count"]==1
    for file in (output/"objects").glob("*.json"):
        assert hashlib.sha256(file.read_bytes()).hexdigest()==file.stem
    with pytest.raises(ValueError):
        pack([item],output)
