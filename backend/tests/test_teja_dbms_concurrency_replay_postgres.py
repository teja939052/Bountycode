"""Capture and verify public PostgreSQL teaching traces on the disposable runner.

The client replays a finite set of observed schedules; it never connects to a
database or predicts arbitrary concurrent execution. Only synthetic rows in
fresh test-owned schemas are touched. To recapture, explicitly set
BOUNTYCODE_DBMS_CAPTURE_PATH to a new local output file and invoke the runner.
"""
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "frontend/src/components/bc2/content_enrichment_v2/dbmsPostgresObservations.json"
PLAN_FIXTURE = ROOT / "frontend/src/components/bc2/content_enrichment_v2/dbmsPostgresIndexPlan.json"
ENGINE = FIXTURE.with_name("engines.mjs")
EXPECTED = {
    "nonrepeatable": {"read committed": 20, "repeatable read": 10},
    "phantom": {"read committed": 2, "repeatable read": 1},
    "lost-update": {"stale write": 6, "atomic increment": 7},
    "write-skew": {"repeatable read": 0, "serializable": 1},
    "read-committed": {"read committed": "10,20", "read uncommitted": "10,20",
                       "repeatable read": "10,10"},
    "serializable": {"read committed": 2, "serializable": 1},
    "shared-lock": {"share": "allowed", "update": "blocked"},
    "exclusive-lock": {"share": "blocked", "update": "blocked", "plain select": "allowed"},
}


class Trace:
    def __init__(self, a, b):
        self.sessions = {"T1": a, "T2": b}
        self.steps = []

    async def sql(self, session, statement, detail, scalar=False, error=None):
        connection = self.sessions[session]
        try:
            value = (await connection.fetchval(statement) if scalar
                     else await connection.execute(statement))
        except asyncpg.PostgresError as exc:
            # Never swallow an unexpected database error.
            if exc.sqlstate != error:
                raise
            value = f"SQLSTATE {exc.sqlstate}"
        else:
            if error is not None:
                raise AssertionError(f"Expected {error} for {statement}")
        self.steps.append({"session": session, "sql": statement,
                           "observation": str(value), "detail": detail})
        return value

    async def begin(self, session, isolation="read committed"):
        assert isolation in {"read committed", "repeatable read", "serializable", "read uncommitted"}
        await self.sql(session, "BEGIN ISOLATION LEVEL " + isolation.upper(),
                       f"Open a transaction at {isolation.upper()}.")

    async def commit(self, session, error=None):
        await self.sql(session, "COMMIT", "Commit the transaction." if error is None else
                       "PostgreSQL rejects this serializable transaction; retry the whole transaction.",
                       error=error)

    async def scalar(self, session, statement, detail):
        return await self.sql(session, statement, detail, scalar=True)


async def observe(setup, a, b, scenario, mode):
    t = Trace(a, b)
    # Seeds and table definitions are part of the observed transcript.
    t.sessions["Setup"] = setup
    if scenario in {"nonrepeatable", "read-committed", "lost-update", "shared-lock", "exclusive-lock"}:
        await t.sql("Setup", "CREATE TABLE demo (id integer PRIMARY KEY, value integer NOT NULL)",
                    "Initialize a private synthetic table.")
        await t.sql("Setup", "INSERT INTO demo VALUES (1, " + ("5" if scenario == "lost-update" else "10") + ")",
                    "Commit the initial row before either transaction opens.")
    elif scenario == "phantom":
        await t.sql("Setup", "CREATE TABLE demo (id integer PRIMARY KEY, salary integer NOT NULL)",
                    "Initialize a private salary relation.")
        await t.sql("Setup", "INSERT INTO demo VALUES (1, 150), (2, 80)",
                    "Exactly one starting row satisfies salary > 100.")
    elif scenario == "write-skew":
        await t.sql("Setup", "CREATE TABLE demo (id integer PRIMARY KEY, on_duty boolean NOT NULL)",
                    "The application invariant is at least one doctor on duty; no table constraint enforces it.")
        await t.sql("Setup", "INSERT INTO demo VALUES (1, true), (2, true)",
                    "Two doctors initially cover the shift.")
    else:
        assert scenario == "serializable"
        await t.sql("Setup", "CREATE TABLE demo (customer_id integer PRIMARY KEY)",
                    "A single-capacity booking is an application invariant, not a UNIQUE constraint on a slot.")

    if scenario in {"nonrepeatable", "read-committed"}:
        await t.begin("T1", mode)
        await t.begin("T2")
        read = "SELECT value FROM demo WHERE id = 1"
        if scenario == "read-committed":
            await t.sql("T2", "UPDATE demo SET value = 20 WHERE id = 1",
                        "The writer has changed its own version but has not committed.")
            first = await t.scalar("T1", read, "Read while T2 is uncommitted; PostgreSQL does not expose dirty values.")
        else:
            first = await t.scalar("T1", read, "Establish T1's first observation of the same row.")
            await t.sql("T2", "UPDATE demo SET value = 20 WHERE id = 1",
                        "T2 writes the new row version.")
        await t.commit("T2")
        second = await t.scalar("T1", read, "Reread the same row after T2 commits.")
        await t.commit("T1")
        assert first == 10
        result = f"{first},{second}" if scenario == "read-committed" else second
    elif scenario == "phantom":
        await t.begin("T1", mode)
        read = "SELECT count(*) FROM demo WHERE salary > 100"
        assert await t.scalar("T1", read, "Count the rows meeting the predicate.") == 1
        await t.begin("T2")
        await t.sql("T2", "INSERT INTO demo VALUES (3, 200)", "Insert another qualifying row.")
        await t.commit("T2")
        result = await t.scalar("T1", read, "Repeat the identical predicate after the insertion commits.")
        await t.commit("T1")
    elif scenario == "lost-update":
        await t.begin("T1")
        await t.begin("T2")
        read = "SELECT value FROM demo WHERE id = 1"
        first = await t.scalar("T1", read, "Read the starting counter into application memory.")
        second = await t.scalar("T2", read, "The overlapping transaction reads the same counter.")
        assert first == second == 5
        update = ("UPDATE demo SET value = value + 1 WHERE id = 1" if mode == "atomic increment"
                  else "UPDATE demo SET value = 6 WHERE id = 1")
        await t.sql("T1", update, "T1 applies its increment.")
        await t.commit("T1")
        await t.sql("T2", update, "T2 uses the current database value or the stale application value.")
        await t.commit("T2")
        result = await t.scalar("Setup", read, "Observe the committed counter after both increments.")
    elif scenario in {"write-skew", "serializable"}:
        await t.begin("T1", mode)
        await t.begin("T2", mode)
        read = ("SELECT count(*) FROM demo WHERE on_duty" if scenario == "write-skew"
                else "SELECT count(*) FROM demo")
        expected_before = 2 if scenario == "write-skew" else 0
        assert await t.scalar("T1", read, "T1 checks the shared application invariant.") == expected_before
        assert await t.scalar("T2", read, "T2 checks the same state before either writes.") == expected_before
        updates = (["UPDATE demo SET on_duty = false WHERE id = 1",
                    "UPDATE demo SET on_duty = false WHERE id = 2"] if scenario == "write-skew"
                   else ["INSERT INTO demo VALUES (1)", "INSERT INTO demo VALUES (2)"])
        await t.sql("T1", updates[0], "T1 writes one row.")
        await t.sql("T2", updates[1], "T2 writes a different row; no same-row write conflict.")
        await t.commit("T1")
        await t.commit("T2", error="40001" if mode == "serializable" else None)
        result = await t.scalar("Setup", read, "Check the invariant in the final committed data.")
    else:
        await t.begin("T1")
        await t.sql("T1", "SELECT id FROM demo WHERE id = 1 FOR " +
                    ("SHARE" if scenario == "shared-lock" else "UPDATE"),
                    "Acquire an explicit PostgreSQL row lock.", scalar=True)
        await t.begin("T2")
        statement = "SELECT id FROM demo WHERE id = 1"
        if mode != "plain select":
            statement += " FOR " + mode.upper() + " NOWAIT"
        blocked = (mode == "update" or (scenario == "exclusive-lock" and mode == "share"))
        await t.sql("T2", statement,
                    "NOWAIT returns SQLSTATE 55P03 on a conflicting lock; ordinary MVCC reads do not request this row lock."
                    if blocked else "Observe a compatible lock or an ordinary MVCC read.",
                    scalar=True, error="55P03" if blocked else None)
        if blocked:
            await t.sql("T2", "ROLLBACK", "Clear the failed transaction before retrying.")
        else:
            await t.commit("T2")
        await t.commit("T1")
        await t.begin("T2")
        assert await t.scalar("T2", statement, "Retry after T1 releases the row lock.") == 1
        await t.commit("T2")
        result = "blocked" if blocked else "allowed"
    return {"result": result, "steps": t.steps}


async def capture():
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    cluster = os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME", "")
    if (parsed.scheme != "postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.path != "/bountycode_test" or parsed.username != "bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    dsn = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    setup = await asyncpg.connect(dsn, timeout=10, command_timeout=10)
    observations = {}
    try:
        identity = await setup.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity) == ("bountycode_test", "bountyops_test",
                                   os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"], cluster)
        version = await setup.fetchval("SHOW server_version_num")
        for scenario, modes in EXPECTED.items():
            observations[scenario] = {}
            for mode, expected in modes.items():
                schema = "teja_concurrency_" + uuid4().hex
                await setup.execute(f"CREATE SCHEMA {schema}")
                a = b = None
                try:
                    a = await asyncpg.connect(dsn, timeout=10, command_timeout=10)
                    b = await asyncpg.connect(dsn, timeout=10, command_timeout=10)
                    for conn in (setup, a, b):
                        await conn.execute(f"SET search_path TO {schema}")
                        await conn.execute("SET statement_timeout = '3s'")
                        await conn.execute("SET lock_timeout = '2s'")
                    actual = await observe(setup, a, b, scenario, mode)
                    assert actual["result"] == expected, (scenario, mode, actual)
                    observations[scenario][mode] = actual
                finally:
                    if a is not None:
                        await a.close()
                    if b is not None:
                        await b.close()
                    await setup.execute(f"DROP SCHEMA {schema} CASCADE")
        return {"postgresMajor": int(version) // 10000, "scenarios": observations}
    finally:
        await setup.close()


@pytest.mark.asyncio
async def test_postgres_concurrency_observations_match_public_replays():
    actual = await capture()
    output = os.environ.get("BOUNTYCODE_DBMS_CAPTURE_PATH")
    if output:
        # Capture only after all independent expected outcomes passed. Never overwrite.
        with Path(output).open("x", encoding="utf-8") as file:
            json.dump(actual, file, indent=2, ensure_ascii=False)
            file.write("\n")
        return
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert actual["scenarios"] == fixture["scenarios"]
    # Run the real browser-side engine adapter for the same observed cases.
    proc = subprocess.run([
        "node", "--input-type=module", "--eval",
        "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
        "const scenarios=JSON.parse(fs.readFileSync(0,'utf8'));"
        "const engines={nonrepeatable:'pgNonrepeatableRead',phantom:'pgPhantomRead','lost-update':'pgLostUpdate','write-skew':'pgWriteSkew','read-committed':'pgReadCommitted',serializable:'pgSerializable','shared-lock':'pgSharedLock','exclusive-lock':'pgExclusiveLock'};"
        "const output={};for(const [name,modes] of Object.entries(scenarios)){"
        "output[name]={};for(const mode of Object.keys(modes)){"
        "output[name][mode]=runLab(engines[name],{mode});}}"
        "console.log(JSON.stringify(output));", ENGINE.as_uri(),
    ], input=json.dumps(actual["scenarios"]), text=True, capture_output=True, check=True, timeout=15)
    replay = json.loads(proc.stdout)
    for scenario, modes in actual["scenarios"].items():
        for mode, observed in modes.items():
            rendered = replay[scenario][mode]
            assert rendered["result"] == observed["result"]
            assert len(rendered["frames"]) == len(observed["steps"])
            for frame, step in zip(rendered["frames"], observed["steps"]):
                assert frame["rows"][-1] == [step["session"], step["sql"], step["observation"]]


@pytest.mark.asyncio
async def test_postgres_explain_observes_indexed_nested_loop_query_plan():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_query_plan_"+uuid4().hex
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE parents(id integer PRIMARY KEY)")
        await connection.execute("CREATE TABLE children(id integer PRIMARY KEY,parent_id integer NOT NULL,payload text NOT NULL)")
        await connection.execute("INSERT INTO parents SELECT n FROM generate_series(1,100) AS n")
        await connection.execute("INSERT INTO children SELECT n,((n-1)%100)+1,repeat('x',40) FROM generate_series(1,20000) AS n")
        await connection.execute("CREATE INDEX children_parent_id_idx ON children(parent_id)")
        await connection.execute("ANALYZE parents; ANALYZE children")
        raw=await connection.fetchval(
            "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT p.id,c.id FROM parents p JOIN children c ON c.parent_id=p.id WHERE p.id=7")
        plan=json.loads(raw) if isinstance(raw,str) else raw
        root=plan[0]["Plan"]
        nodes=[]
        def visit(node):
            nodes.append(node)
            for child in node.get("Plans",[]): visit(child)
        visit(root)
        assert "Nested Loop" in {node["Node Type"] for node in nodes}
        index_nodes=[node for node in nodes if node.get("Index Name")=="children_parent_id_idx"
                     and node["Node Type"] in {"Index Scan","Index Only Scan","Bitmap Index Scan"}]
        assert index_nodes, [(node.get("Node Type"),node.get("Index Name")) for node in nodes]
        rows=await connection.fetch(
            "SELECT p.id AS parent_id,c.id AS child_id FROM parents p JOIN children c ON c.parent_id=p.id WHERE p.id=7 ORDER BY c.id")
        assert len(rows)==200 and all(row["parent_id"]==7 for row in rows)
        major=int(await connection.fetchval("SHOW server_version_num"))//10000
        observed={
            "postgresMajor":major,
            "query":"SELECT p.id,c.id FROM parents p JOIN children c ON c.parent_id=p.id WHERE p.id=7",
            "nodes":[{"type":node["Node Type"],"relation":node.get("Relation Name"),
                      "index":node.get("Index Name"),"estimatedRows":node.get("Plan Rows"),
                      "actualRows":node.get("Actual Rows"),"loops":node.get("Actual Loops")}
                     for node in nodes],
            "rowCount":len(rows),
        }
        output=os.environ.get("BOUNTYCODE_DBMS_PLAN_CAPTURE_PATH")
        if output:
            with Path(output).open("x",encoding="utf-8") as file:
                json.dump(observed,file,indent=2)
                file.write("\n")
        else:
            fixture=json.loads(PLAN_FIXTURE.read_text(encoding="utf-8"))
            assert observed["rowCount"]==fixture["rowCount"]==200
            assert observed["query"]==fixture["query"]
            if observed["postgresMajor"]==fixture["postgresMajor"]:
                assert observed["nodes"]==fixture["nodes"]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()
