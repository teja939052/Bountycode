"""Compare the existing scalar-subquery lesson model with actual PostgreSQL."""
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import pytest

ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/"frontend/src/components/bc2/content_enrichment_v2/engines.mjs"


@pytest.mark.asyncio
async def test_scalar_subquery_cardinality_matches_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_scalar_subquery_"+uuid4().hex
    cases=[{"values":""},{"values":"42"},{"values":"42,43"}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE subquery_values(value integer NOT NULL)")
        observed=[]
        for values in ([],[42],[42,43]):
            await connection.execute("DELETE FROM subquery_values")
            if values:
                await connection.executemany("INSERT INTO subquery_values VALUES ($1)",[(value,) for value in values])
            try:
                scalar=await connection.fetchval(
                    "SELECT (SELECT value FROM subquery_values ORDER BY value)")
            except asyncpg.PostgresError as exc:
                observed.append(f"SQLSTATE {exc.sqlstate}")
            else:
                observed.append(scalar)
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlScalarSubquery',input).result)));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==[None,42,"SQLSTATE 21000"]
        assert modeled[:2]==observed[:2]
        assert modeled[2]=="ERROR: scalar subquery returned more than one row"
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_in_subquery_null_membership_matches_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_in_subquery_"+uuid4().hex
    cases=[
        {"candidate":"3","values":""},
        {"candidate":"3","values":"2,3,NULL"},
        {"candidate":"4","values":"2,3,NULL"},
        {"candidate":"NULL","values":""},
        {"candidate":"NULL","values":"2"},
    ]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE subquery_values(value integer)")
        observed=[]
        for case in cases:
            await connection.execute("DELETE FROM subquery_values")
            values=[] if not case["values"] else [None if v.strip().upper()=="NULL" else int(v) for v in case["values"].split(",")]
            if values:
                await connection.executemany("INSERT INTO subquery_values VALUES ($1)",[(value,) for value in values])
            result=await connection.fetchval(
                "SELECT ($1::integer) IN (SELECT value FROM subquery_values)",
                None if case["candidate"]=="NULL" else int(case["candidate"]))
            observed.append("UNKNOWN" if result is None else str(result).upper())
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlInSubquery',input).result)));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==modeled==["FALSE","TRUE","UNKNOWN","FALSE","UNKNOWN"]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_derived_table_group_filter_matches_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_derived_table_"+uuid4().hex
    inputs={"rows":"East:e1,East:e2,West:w1,North:n1,North:n2,North:n3","alias":"d","minCount":"2"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE employees(department text NOT NULL, employee_id text PRIMARY KEY)")
        entries=[(department,employee) for pair in inputs["rows"].split(",") for department,employee in [pair.split(":")]]
        await connection.executemany("INSERT INTO employees VALUES ($1,$2)",entries)
        actual=await connection.fetch(
            "SELECT d.department,d.n FROM (SELECT department,COUNT(*) AS n FROM employees GROUP BY department) AS d WHERE d.n >= $1 ORDER BY d.department",
            int(inputs["minCount"]))
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(runLab('sqlDerivedTable',input)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        actual_rows=[(row["department"],row["n"]) for row in actual]
        model_rows=[(row["department"],row["n"]) for row in modeled["derived"]]
        assert actual_rows==model_rows==[("East",2),("North",3)]
        assert modeled["result"]==len(actual_rows)
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_named_cte_grouped_totals_match_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_named_cte_"+uuid4().hex
    inputs={"rows":"1:120,2:40,1:30,3:80","name":"totals"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE orders(customer_id integer NOT NULL,amount integer NOT NULL)")
        entries=[tuple(map(int,row.split(":"))) for row in inputs["rows"].split(",")]
        await connection.executemany("INSERT INTO orders VALUES ($1,$2)",entries)
        actual=await connection.fetch(
            "WITH totals AS (SELECT customer_id,SUM(amount) AS total FROM orders GROUP BY customer_id) "
            "SELECT customer_id,total FROM totals ORDER BY customer_id")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(runLab('sqlNamedCte',input)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        actual_rows=[(row["customer_id"],row["total"]) for row in actual]
        model_rows=[(row["customer"],row["sum"]) for row in modeled["rows"]]
        assert actual_rows==model_rows==[(1,150),(2,40),(3,80)]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_exists_and_not_exists_match_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_exists_"+uuid4().hex
    orders="10:1:80:paid,11:1:NULL:pending,12:2:20:paid,13:4:80:paid,14:NULL:10:paid"
    cases=[
        {"customers":"1,2,3,4","orders":orders,"selectValue":"1","mode":"EXISTS"},
        {"customers":"1,2,3,4","orders":orders,"selectValue":"NULL","mode":"EXISTS"},
        {"customers":"1,2,3,4","orders":orders,"selectValue":"amount","mode":"NOT EXISTS"},
    ]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE customers(id integer PRIMARY KEY)")
        await connection.execute("CREATE TABLE orders(id integer PRIMARY KEY,customer_id integer REFERENCES customers(id),amount integer,status text NOT NULL)")
        await connection.executemany("INSERT INTO customers VALUES ($1)",[(i,) for i in range(1,5)])
        order_rows=[]
        for entry in orders.split(","):
            order_id,customer,amount,status=entry.split(":")
            order_rows.append((int(order_id),None if customer=="NULL" else int(customer),None if amount=="NULL" else int(amount),status))
        await connection.executemany("INSERT INTO orders VALUES ($1,$2,$3,$4)",order_rows)
        observed=[]
        for case in cases:
            polarity="NOT EXISTS" if case["mode"]=="NOT EXISTS" else "EXISTS"
            rows=await connection.fetch(
                f"SELECT c.id FROM customers c WHERE {polarity} (SELECT {case['selectValue']} FROM orders o WHERE o.customer_id=c.id AND o.status='paid') ORDER BY c.id")
            observed.append([row["id"] for row in rows])
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlExists',input).result)));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==modeled==[[1,2,4],[1,2,4],[3]]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_correlated_department_average_matches_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_correlated_mean_"+uuid4().hex
    inputs={"employees":"e1:A:100,e2:A:200,e3:B:50,e4:B:150,e5:C:NULL,e6:C:NULL"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE employees(employee_id text PRIMARY KEY,department text NOT NULL,salary integer)")
        entries=[]
        for record in inputs["employees"].split(","):
            employee,department,salary=record.split(":")
            entries.append((employee,department,None if salary=="NULL" else int(salary)))
        await connection.executemany("INSERT INTO employees VALUES ($1,$2,$3)",entries)
        actual=await connection.fetch(
            "SELECT e.employee_id,e.department,e.salary,"
            "(SELECT AVG(d.salary) FROM employees d WHERE d.department=e.department) AS department_mean,"
            "e.salary > (SELECT AVG(d.salary) FROM employees d WHERE d.department=e.department) AS above_mean "
            "FROM employees e ORDER BY e.employee_id")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(runLab('sqlCorrelatedMean',input)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        actual_rows=[(row["employee_id"],row["department"],row["salary"],
                      None if row["department_mean"] is None else float(row["department_mean"]),
                      "UNKNOWN" if row["above_mean"] is None else str(row["above_mean"]).upper())
                     for row in actual]
        model_rows=[(row["employee"],row["department"],row["salary"],row["departmentMean"],row["comparison"])
                    for row in modeled["rows"]]
        assert actual_rows==model_rows
        assert modeled["result"]==["e2","e4"]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_all_quantifier_truth_matches_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_all_quantifier_"+uuid4().hex
    cases=[{"candidate":"10","values":"2,5,9"},{"candidate":"10","values":""},
           {"candidate":"10","values":"2,NULL"},{"candidate":"10","values":"20,NULL"},
           {"candidate":"NULL","values":""}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE quantifier_values(value integer)")
        observed=[]
        for case in cases:
            await connection.execute("DELETE FROM quantifier_values")
            values=[] if not case["values"] else [None if v.strip().upper()=="NULL" else int(v) for v in case["values"].split(",")]
            if values:
                await connection.executemany("INSERT INTO quantifier_values VALUES ($1)",[(value,) for value in values])
            result=await connection.fetchval(
                "SELECT ($1::integer) > ALL (SELECT value FROM quantifier_values)",
                None if case["candidate"]=="NULL" else int(case["candidate"]))
            observed.append("UNKNOWN" if result is None else str(result).upper())
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlAll',input).result)));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==modeled==["TRUE","TRUE","UNKNOWN","FALSE","TRUE"]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_union_and_union_all_duplicate_null_rows_match_postgres_and_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_union_"+uuid4().hex
    base={"left":"1,2,2,NULL","right":"2,3,NULL"}
    cases=[{**base,"mode":"UNION"},{**base,"mode":"UNION ALL"}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE first_values(value integer)")
        await connection.execute("CREATE TABLE second_values(value integer)")
        for table,raw in (("first_values",base["left"]),("second_values",base["right"])):
            vals=[None if value.strip().upper()=="NULL" else int(value) for value in raw.split(",")]
            await connection.executemany(f"INSERT INTO {table} VALUES ($1)",[(value,) for value in vals])
        observed=[]
        for case in cases:
            op=case["mode"]
            rows=await connection.fetch(
                f"SELECT value FROM (SELECT value FROM first_values {op} SELECT value FROM second_values) AS combined ORDER BY value NULLS FIRST")
            observed.append([row["value"] for row in rows])
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlSetUnion',input).rows.map(row=>row.value))));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        order=lambda values:sorted(values,key=lambda value:(value is not None,0 if value is None else value))
        assert [order(values) for values in observed]==[order(values) for values in modeled]
        assert observed==[[None,1,2,3],[None,None,1,2,2,2,3]]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_intersect_and_except_deduplicate_and_match_null_rows_in_postgres():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_set_difference_"+uuid4().hex
    base={"left":"1,2,2,NULL,4","right":"2,3,NULL,2,NULL"}
    cases=[{**base,"mode":"INTERSECT"},{**base,"mode":"EXCEPT"}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE first_values(value integer)")
        await connection.execute("CREATE TABLE second_values(value integer)")
        for table,raw in (("first_values",base["left"]),("second_values",base["right"])):
            values=[None if value.strip().upper()=="NULL" else int(value) for value in raw.split(",")]
            await connection.executemany(f"INSERT INTO {table} VALUES ($1)",[(value,) for value in values])
        observed=[]
        for case in cases:
            op=case["mode"]
            rows=await connection.fetch(
                f"SELECT value FROM (SELECT value FROM first_values {op} SELECT value FROM second_values) AS combined ORDER BY value NULLS FIRST")
            observed.append([row["value"] for row in rows])
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlSetUnion',input).rows.map(row=>row.value))));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        order=lambda values:sorted(values,key=lambda value:(value is not None,0 if value is None else value))
        normalized_observed=[order(values) for values in observed]
        normalized_modeled=[order(values) for values in modeled]
        assert normalized_observed==normalized_modeled==[[None,2],[1,4]]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_check_constraint_false_and_unknown_match_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_check_truth_"+uuid4().hex
    rows="a:-1,b:0,c:5,d:NULL"
    cases=[{"rows":rows,"mode":"CHECK"},{"rows":rows,"mode":"CHECK + NOT NULL"}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        observed=[]
        for mode,table in (("CHECK","check_only"),("CHECK + NOT NULL","check_not_null")):
            suffix=" NOT NULL" if mode.endswith("NOT NULL") else ""
            await connection.execute(f"CREATE TABLE {table}(id text PRIMARY KEY, price integer{suffix} CHECK(price >= 0))")
            accepted=[]
            for entry in rows.split(","):
                row_id,raw_price=entry.split(":")
                price=None if raw_price.upper()=="NULL" else int(raw_price)
                try:
                    async with connection.transaction():
                        await connection.execute(f"INSERT INTO {table} VALUES ($1,$2)",row_id,price)
                except asyncpg.PostgresError:
                    continue
                accepted.append(row_id)
            observed.append(accepted)
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlCheckConstraint',input).rows.map(row=>row.row))));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==modeled==[["b","c","d"],["b","c"]]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_primary_and_foreign_key_acceptance_matches_postgres_and_models():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_referential_keys_"+uuid4().hex
    pk_rows="1:orderA,2:orderB,2:duplicate,NULL:missing,3:orderC"
    fk_parents="1,2,3"
    fk_children="a:1,b:NULL,c:4,d:2"
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE pk_values(key integer PRIMARY KEY,value text NOT NULL)")
        pk_accepted=[]
        for entry in pk_rows.split(","):
            raw_key,value=entry.split(":")
            key=None if raw_key.upper()=="NULL" else int(raw_key)
            try:
                async with connection.transaction():
                    await connection.execute("INSERT INTO pk_values VALUES ($1,$2)",key,value)
            except asyncpg.PostgresError:
                continue
            pk_accepted.append((key,value))
        await connection.execute("CREATE TABLE parents(id integer PRIMARY KEY)")
        await connection.execute("CREATE TABLE children(id text PRIMARY KEY,parent_id integer REFERENCES parents(id))")
        await connection.executemany("INSERT INTO parents VALUES ($1)",[(int(value),) for value in fk_parents.split(",")])
        fk_accepted=[]
        for entry in fk_children.split(","):
            child,raw_parent=entry.split(":")
            parent=None if raw_parent.upper()=="NULL" else int(raw_parent)
            try:
                async with connection.transaction():
                    await connection.execute("INSERT INTO children VALUES ($1,$2)",child,parent)
            except asyncpg.PostgresError:
                continue
            fk_accepted.append((child,parent))
        cases=[
            ("sqlPrimaryKey",{"rows":pk_rows}),
            ("sqlForeignKey",{"parents":fk_parents,"children":fk_children}),
        ]
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(([engine,input])=>runLab(engine,input).rows)));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled_pk,modeled_fk=json.loads(proc.stdout)
        assert pk_accepted==[(row["key"],row["value"]) for row in modeled_pk]==[(1,"orderA"),(2,"orderB"),(3,"orderC")]
        assert fk_accepted==[(row["child"],None if row["parent"]=="NULL" else row["parent"]) for row in modeled_fk]==[("a",1),("b",None),("d",2)]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_unique_null_policies_match_postgres_and_lesson_model():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_unique_nulls_"+uuid4().hex
    rows="a:a@x,b:b@x,c:a@x,d:NULL,e:NULL"
    cases=[{"rows":rows,"nullPolicy":"NULLS DISTINCT"},{"rows":rows,"nullPolicy":"NULLS NOT DISTINCT"}]
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        version=int(await connection.fetchval("SHOW server_version_num"))
        assert version>=150000, f"NULLS NOT DISTINCT requires PostgreSQL 15+, got {version}"
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        observed=[]
        for mode,table in (("DISTINCT","unique_distinct"),("NOT DISTINCT","unique_not_distinct")):
            await connection.execute(f"CREATE TABLE {table}(row_id text PRIMARY KEY, value text UNIQUE NULLS {mode})")
            accepted=[]
            for entry in rows.split(","):
                row_id,raw_value=entry.split(":")
                value=None if raw_value.upper()=="NULL" else raw_value
                try:
                    async with connection.transaction():
                        await connection.execute(f"INSERT INTO {table} VALUES ($1,$2)",row_id,value)
                except asyncpg.PostgresError:
                    continue
                accepted.append(row_id)
            observed.append(accepted)
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const cases=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(cases.map(input=>runLab('sqlUniqueConstraint',input).rows.map(row=>row.row))));",ENGINE.as_uri(),
        ],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert observed==modeled==[["a","b","d","e"],["a","b","d"]]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_explicit_insert_update_and_delete_match_postgres_and_models():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_dml_"+uuid4().hex
    inputs={
        "insert":{"schemaColumns":"id,price,name","columns":"name,id,price","values":"Pen,1,4"},
        "update":{"rows":"1:4,2:15,3:20","whereId":"2","newPrice":"25"},
        "delete":{"rows":"1:Pen,2:Pencil,3:Book","whereId":"2"},
        "deleteAll":{"rows":"1:Pen,2:Pencil,3:Book","whereId":"ALL"},
    }
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE products(id integer PRIMARY KEY,price integer NOT NULL,name text NOT NULL)")
        await connection.execute("CREATE TABLE products_all(id integer PRIMARY KEY,price integer NOT NULL,name text NOT NULL)")
        inserted=await connection.fetchrow(
            "INSERT INTO products (name,id,price) VALUES ($1,$2,$3) RETURNING id,name,price",
            "Pen",1,4)
        await connection.executemany("INSERT INTO products VALUES ($1,$2,$3)",[(2,15,"Pencil"),(3,20,"Book")])
        await connection.executemany("INSERT INTO products_all VALUES ($1,$2,$3)",[(1,4,"Pen"),(2,15,"Pencil"),(3,20,"Book")])
        updated_count=await connection.execute("UPDATE products SET price=$1 WHERE id=$2",25,2)
        updated=await connection.fetch("SELECT id,price FROM products ORDER BY id")
        deleted_count=await connection.execute("DELETE FROM products WHERE id=$1",2)
        remaining=await connection.fetch("SELECT id,name FROM products ORDER BY id")
        delete_all_count=await connection.execute("DELETE FROM products_all")
        count=lambda result:int(result.rsplit(" ",1)[1])
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify({insert:runLab('sqlInsertExplicit',input.insert),"
            "update:runLab('sqlUpdate',input.update),delete:runLab('sqlDelete',input.delete),"
            "deleteAll:runLab('sqlDelete',input.deleteAll)}));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert (inserted["id"],inserted["name"],inserted["price"])==(
            modeled["insert"]["rows"][0]["id"],modeled["insert"]["rows"][0]["name"],modeled["insert"]["rows"][0]["price"])
        assert count(updated_count)==modeled["update"]["result"]==1
        assert [(row["id"],row["price"]) for row in updated]==[
            (row["id"],row["price"]) for row in modeled["update"]["rows"]]
        assert count(deleted_count)==len(modeled["delete"]["deleted"])==1
        assert [(row["id"],row["name"]) for row in remaining]==[
            (row["id"],row["value"]) for row in modeled["delete"]["rows"]]
        assert count(delete_all_count)==len(modeled["deleteAll"]["deleted"])==3
        assert await connection.fetchval("SELECT count(*) FROM products_all")==0
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_create_table_commit_and_rollback_match_postgres_and_models():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_transaction_lifecycle_"+uuid4().hex
    inputs={
        "create":{"tableName":"items","columns":"id:INTEGER:PRIMARY KEY,name:VARCHAR(50):NOT NULL"},
        "commit":{"accounts":"A:100,B:50","from":"A","to":"B","amount":"20","decision":"COMMIT"},
        "rollback":{"accounts":"A:100,B:50","from":"A","to":"B","amount":"20","decision":"ROLLBACK"},
    }
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE items(id integer PRIMARY KEY,name varchar(50) NOT NULL)")
        columns=await connection.fetch(
            "SELECT column_name,data_type,is_nullable FROM information_schema.columns "
            "WHERE table_schema=$1 AND table_name='items' ORDER BY ordinal_position",schema)
        count_after_create=await connection.fetchval("SELECT count(*) FROM items")
        await connection.execute("CREATE TABLE accounts(name text PRIMARY KEY,balance integer NOT NULL)")
        await connection.executemany("INSERT INTO accounts VALUES ($1,$2)",[("A",100),("B",50)])
        async with connection.transaction():
            await connection.execute("UPDATE accounts SET balance=balance-20 WHERE name='A'")
            await connection.execute("UPDATE accounts SET balance=balance+20 WHERE name='B'")
        committed=await connection.fetch("SELECT name,balance FROM accounts ORDER BY name")
        await connection.execute("UPDATE accounts SET balance=CASE name WHEN 'A' THEN 100 ELSE 50 END")
        transaction=connection.transaction()
        await transaction.start()
        await connection.execute("UPDATE accounts SET balance=balance-20 WHERE name='A'")
        await connection.execute("UPDATE accounts SET balance=balance+20 WHERE name='B'")
        await transaction.rollback()
        rolled_back=await connection.fetch("SELECT name,balance FROM accounts ORDER BY name")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify({create:runLab('sqlCreateTable',input.create),"
            "commit:runLab('sqlTransactionDecision',input.commit),"
            "rollback:runLab('sqlTransactionDecision',input.rollback)}));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert [(row["column_name"],row["data_type"],row["is_nullable"]) for row in columns]==[
            ("id","integer","NO"),("name","character varying","NO")]
        assert count_after_create==modeled["create"]["result"]==0
        assert [(row["name"],row["balance"]) for row in committed]==[
            (row["account"],row["balance"]) for row in modeled["commit"]["rows"]]==[("A",80),("B",70)]
        assert [(row["name"],row["balance"]) for row in rolled_back]==[
            (row["account"],row["balance"]) for row in modeled["rollback"]["rows"]]==[("A",100),("B",50)]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_savepoint_rollback_preserves_earlier_pending_work():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_savepoint_"+uuid4().hex
    inputs={"accounts":"A:100,B:50,C:20","firstFrom":"A","firstTo":"B","firstAmount":"10",
            "optionalFrom":"B","optionalTo":"C","optionalAmount":"15"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE accounts(name text PRIMARY KEY,balance integer NOT NULL)")
        await connection.executemany("INSERT INTO accounts VALUES ($1,$2)",[("A",100),("B",50),("C",20)])
        transaction=connection.transaction()
        await transaction.start()
        await connection.execute("UPDATE accounts SET balance=balance-10 WHERE name='A'")
        await connection.execute("UPDATE accounts SET balance=balance+10 WHERE name='B'")
        await connection.execute("SAVEPOINT optional_work")
        await connection.execute("UPDATE accounts SET balance=balance-15 WHERE name='B'")
        await connection.execute("UPDATE accounts SET balance=balance+15 WHERE name='C'")
        await connection.execute("ROLLBACK TO SAVEPOINT optional_work")
        actual=await connection.fetch("SELECT name,balance FROM accounts ORDER BY name")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(runLab('sqlSavepoint',input)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert [(row["name"],row["balance"]) for row in actual]==[
            (row["account"],row["balance"]) for row in modeled["rows"]]==[("A",90),("B",60),("C",20)]
        assert modeled["result"]=="ROLLED BACK TO SAVEPOINT"
        await transaction.commit()
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_failed_second_write_rolls_back_atomic_transfer():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_atomic_failure_"+uuid4().hex
    inputs={"accounts":"A:100,B:50","from":"A","to":"B","amount":"20",
            "decision":"COMMIT","failAfterDebit":"true"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE accounts(name text PRIMARY KEY,balance integer NOT NULL CHECK(name <> 'B' OR balance <= 60))")
        await connection.executemany("INSERT INTO accounts VALUES ($1,$2)",[("A",100),("B",50)])
        transaction=connection.transaction()
        await transaction.start()
        await connection.execute("UPDATE accounts SET balance=balance-20 WHERE name='A'")
        try:
            await connection.execute("UPDATE accounts SET balance=balance+20 WHERE name='B'")
        except asyncpg.CheckViolationError:
            await transaction.rollback()
        else:
            await transaction.commit()
            raise AssertionError("the second write should violate the fixture's balance bound")
        actual=await connection.fetch("SELECT name,balance FROM accounts ORDER BY name")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(runLab('sqlTransactionDecision',input)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert [(row["name"],row["balance"]) for row in actual]==[
            (row["account"],row["balance"]) for row in modeled["rows"]]==[("A",100),("B",50)]
        assert modeled["result"]=="ROLLBACK"
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_rank_peers_and_running_total_match_postgres_windows():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_window_rank_"+uuid4().hex
    rank_rows="10:80,11:NULL,12:20,13:80"
    window_rows="A:10:80,A:12:20,A:13:80"
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE orders(id integer PRIMARY KEY,amount integer)")
        entries=[(int(order),None if amount=="NULL" else int(amount)) for order,amount in
                 (row.split(":") for row in rank_rows.split(","))]
        await connection.executemany("INSERT INTO orders VALUES ($1,$2)",entries)
        sql={
            "RANK":"SELECT id,RANK() OVER (ORDER BY amount DESC) AS position FROM orders WHERE amount IS NOT NULL ORDER BY id",
            "DENSE_RANK":"SELECT id,DENSE_RANK() OVER (ORDER BY amount DESC) AS position FROM orders WHERE amount IS NOT NULL ORDER BY id",
            "ROW_NUMBER":"SELECT id,ROW_NUMBER() OVER (ORDER BY amount ASC,id ASC) AS position FROM orders WHERE amount IS NOT NULL ORDER BY id",
        }
        actual={mode:[tuple(row.values()) for row in await connection.fetch(query)] for mode,query in sql.items()}
        await connection.execute("CREATE TABLE window_rows(grp text NOT NULL,order_id integer PRIMARY KEY,amount integer NOT NULL)")
        windows=[tuple([group,int(order),int(amount)]) for group,order,amount in
                 (row.split(":") for row in window_rows.split(","))]
        await connection.executemany("INSERT INTO window_rows VALUES ($1,$2,$3)",windows)
        actual_window=await connection.fetch(
            "SELECT grp,order_id,amount,SUM(amount) OVER (PARTITION BY grp ORDER BY order_id "
            "ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total FROM window_rows ORDER BY grp,order_id")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "const ranks=Object.fromEntries(['RANK','DENSE_RANK','ROW_NUMBER'].map(mode=>[mode,runLab('sqlRankPeers',{rows:input.rankRows,inspectId:'12',mode}).rows.map(row=>[row.id,row.rank])]));"
            "const window=runLab('sqlWindowFrame',{rows:input.windowRows,mode:'ROWS',inspect:'3'});"
            "console.log(JSON.stringify({ranks,window:window.rows.map(row=>[row.group,row.key,row.value,row.total])}));",ENGINE.as_uri(),
        ],input=json.dumps({"rankRows":rank_rows,"windowRows":window_rows}),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        for mode in sql:
            assert actual[mode]==[tuple(row) for row in modeled["ranks"][mode]]
        assert [(row["grp"],row["order_id"],row["amount"],row["running_total"]) for row in actual_window]==[
            tuple(row) for row in modeled["window"]]==[("A",10,80,80),("A",12,20,100),("A",13,80,180)]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_active_users_view_tracks_base_table_changes():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_active_view_"+uuid4().hex
    initial={"rows":"1:1,2:0,3:NULL,4:1"}
    updated={"rows":"1:1,2:1,3:NULL,4:1"}
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='5s'")
        await connection.execute("CREATE TABLE users(id integer PRIMARY KEY,active boolean)")
        records=[tuple([int(user),None if flag.upper()=="NULL" else flag=="1"])
                 for user,flag in (row.split(":") for row in initial["rows"].split(","))]
        await connection.executemany("INSERT INTO users VALUES ($1,$2)",records)
        await connection.execute("CREATE VIEW active_users AS SELECT id FROM users WHERE active = TRUE")
        before=await connection.fetch("SELECT id FROM active_users ORDER BY id")
        await connection.execute("UPDATE users SET active=TRUE WHERE id=2")
        after=await connection.fetch("SELECT id FROM active_users ORDER BY id")
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const input=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify({before:runLab('sqlActiveUsersView',input.before).rows.map(row=>row.id),"
            "after:runLab('sqlActiveUsersView',input.after).rows.map(row=>row.id)}));",ENGINE.as_uri(),
        ],input=json.dumps({"before":initial,"after":updated}),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert [row["id"] for row in before]==modeled["before"]==[1,4]
        assert [row["id"] for row in after]==modeled["after"]==[1,2,4]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()


@pytest.mark.asyncio
async def test_composite_index_leading_prefix_matches_postgres_observation():
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    cluster=os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME","")
    if (parsed.scheme!="postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path!="/bountycode_test" or parsed.username!="bountyops_test"
            or not cluster.startswith("bountycode-release-") or parsed.query or parsed.fragment):
        pytest.fail("Use the maintained disposable PostgreSQL release runner")
    connection=await asyncpg.connect(url.replace("postgresql+asyncpg://","postgresql://",1),timeout=10)
    schema="teja_composite_prefix_"+uuid4().hex
    try:
        identity=await connection.fetchrow(
            "SELECT current_database(), current_user, host(inet_server_addr()), current_setting('cluster_name')")
        assert tuple(identity)==("bountycode_test","bountyops_test",
                                 os.environ["BOUNTYCODE_TEST_SERVER_ADDRESS"],cluster)
        await connection.execute(f"CREATE SCHEMA {schema}")
        await connection.execute(f"SET search_path TO {schema}")
        await connection.execute("SET statement_timeout='10s'")
        await connection.execute("CREATE TABLE events(tenant_id integer NOT NULL,created_at integer NOT NULL)")
        await connection.execute("INSERT INTO events SELECT n % 100,n FROM generate_series(1,100000) AS n")
        await connection.execute("CREATE INDEX events_tenant_created_idx ON events(tenant_id,created_at)")
        await connection.execute("ANALYZE events")
        raw_plan=await connection.fetchval(
            "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT created_at FROM events "
            "WHERE tenant_id=42 AND created_at >= 40042 AND created_at < 50042")
        plan=json.loads(raw_plan) if isinstance(raw_plan,str) else raw_plan
        nodes=[]
        def visit(node):
            nodes.append(node)
            for child in node.get("Plans",[]): visit(child)
        visit(plan[0]["Plan"])
        index_nodes=[node for node in nodes if node.get("Index Name")=="events_tenant_created_idx"]
        assert index_nodes, [(node.get("Node Type"),node.get("Index Name")) for node in nodes]
        result_counts=[
            await connection.fetchval("SELECT count(*) FROM events WHERE tenant_id=42 AND created_at >= 40042 AND created_at < 50042"),
            await connection.fetchval("SELECT count(*) FROM events WHERE tenant_id=42"),
            await connection.fetchval("SELECT count(*) FROM events WHERE created_at >= 40042 AND created_at < 50042"),
        ]
        inputs=["leading-and-next-range","leading-only","second-only"]
        proc=subprocess.run([
            "node","--input-type=module","--eval",
            "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
            "const inputs=JSON.parse(fs.readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(inputs.map(predicate=>runLab('sqlIndexPrefix',{keys:'tenant_id,created_at',predicate}).result)));",ENGINE.as_uri(),
        ],input=json.dumps(inputs),text=True,capture_output=True,check=True,timeout=15)
        modeled=json.loads(proc.stdout)
        assert result_counts==[100,1000,10000]
        assert modeled==[2,1,0]
    finally:
        await connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        await connection.close()
