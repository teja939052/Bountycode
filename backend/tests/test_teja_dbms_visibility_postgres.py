"""Compare the public DBMS teaching model with two real PostgreSQL connections.

Run only through scripts/run_release_postgres.py in a clean checkout. The runner
provides a uniquely named disposable cluster; no application or learner tables
are used. A fresh test-owned schema is removed after every case.
"""
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.mark.asyncio
@pytest.mark.parametrize("isolation,mode", [
    ("READ COMMITTED", "postgres committed"),
    ("READ COMMITTED", "postgres uncommitted"),
    ("REPEATABLE READ", "postgres committed"),
])
@pytest.mark.parametrize("committed,pending", [(100, 70), (0, 70), (1000, 0)])
async def test_teaching_visibility_matches_postgres(isolation, mode, committed, pending):
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    expected_cluster = os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME", "")
    if (parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.path != "/bountycode_test"
            or not expected_cluster.startswith("bountycode-release-")):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    engine = create_async_engine(url)
    schema = "teja_dbms_" + uuid4().hex
    created = False
    try:
        async with engine.begin() as setup:
            identity = (await setup.execute(text(
                "SELECT current_database(), current_user, host(inet_server_addr()), "
                "current_setting('cluster_name')"
            ))).one()
            assert tuple(identity) == (
                "bountycode_test", "bountyops_test",
                os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"], expected_cluster,
            )
            await setup.execute(text(f"CREATE SCHEMA {schema}"))
            await setup.execute(text(f"CREATE TABLE {schema}.account (id integer PRIMARY KEY, balance integer NOT NULL)"))
            await setup.execute(text(f"INSERT INTO {schema}.account VALUES (1, :balance)"), {"balance": committed})
        created = True
        async with engine.connect() as writer, engine.connect() as reader:
            await reader.execution_options(isolation_level=isolation)
            async with writer.begin() as transaction, reader.begin():
                await writer.execute(text("SET LOCAL statement_timeout = '3s'"))
                await reader.execute(text("SET LOCAL statement_timeout = '3s'"))
                await writer.execute(text(f"UPDATE {schema}.account SET balance = :balance WHERE id = 1"), {"balance": pending})
                assert (await writer.execute(text(f"SELECT balance FROM {schema}.account WHERE id = 1"))).scalar_one() == pending
                observed = (await reader.execute(text(f"SELECT balance FROM {schema}.account WHERE id = 1"))).scalar_one()
                assert observed == committed
                await transaction.rollback()
                after_rollback = (await reader.execute(text(f"SELECT balance FROM {schema}.account WHERE id = 1"))).scalar_one()
                assert after_rollback == committed
        root = Path(__file__).resolve().parents[2]
        module = root / "frontend/src/components/bc2/content_enrichment_v2/engines.mjs"
        result = subprocess.run([
            "node", "--input-type=module", "--eval",
            "import fs from 'node:fs'; const {runLab}=await import(process.argv[1]); "
            "console.log(JSON.stringify(runLab('transactionVisibility',JSON.parse(fs.readFileSync(0,'utf8')))));",
            module.as_uri(),
        ], input=json.dumps({"committed": committed, "pending": pending, "mode": mode}),
            text=True, capture_output=True, check=True, timeout=15)
        model = json.loads(result.stdout)
        assert model["result"] == observed
        final = {cell["label"]: cell["value"] for cell in model["frames"][-1]["cells"]}
        assert final["Committed balance"] == str(after_rollback)
        assert final["Earlier T2 observation"] == str(observed)
    finally:
        if created:
            async with engine.begin() as cleanup:
                await cleanup.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        await engine.dispose()
