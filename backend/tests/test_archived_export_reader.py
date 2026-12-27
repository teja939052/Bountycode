"""Retired source is readable offline; no live connection or missing-file success."""
import json
from datetime import timezone
import pytest
from app.scripts.migration.reader import ExportReader


@pytest.mark.asyncio
async def test_export_counts_and_resume(tmp_path):
    a,b="0"*24,"1"*24
    (tmp_path/"users.json").write_text(json.dumps([
        {"_id":{"$oid":b},"created_at":{"$date":"2026-01-01T00:00:00Z"}},
        {"_id":{"$oid":a},"counter":{"$numberLong":"42"}},
    ]),encoding="utf-8")
    reader=ExportReader(tmp_path)
    await reader.connect()
    assert await reader.collection_count("users")==2
    batches=[batch async for batch in reader.find_all("users",batch_size=1)]
    assert [batch[0]["_id"] for batch in batches]==[a,b]
    assert batches[0][0]["counter"]==42
    assert batches[1][0]["created_at"].tzinfo==timezone.utc
    assert [row async for batch in reader.find_all("users",after_id=a) for row in batch]==batches[1]
    with pytest.raises(ValueError):
        await reader.collection_count("missing")
    with pytest.raises(ValueError):
        await reader.collection_count("../users")
    await reader.disconnect()
    with pytest.raises(RuntimeError):
        await reader.collection_count("users")


@pytest.mark.asyncio
async def test_duplicate_identifiers_rejected(tmp_path):
    (tmp_path/"users.jsonl").write_text('{"_id":"duplicate"}\n{"_id":"duplicate"}\n',encoding="utf-8")
    reader=ExportReader(tmp_path)
    await reader.connect()
    with pytest.raises(ValueError,match="Duplicate"):
        await reader.collection_count("users")
