"""Focused analytics column inventory; no application imports or DDL execution."""
import ast
import asyncio
import getpass
import hashlib
import re
from pathlib import Path

TABLES = {'analytics_events': 'AnalyticsEvent', 'analytics_rollups': 'AnalyticsRollup'}
MODEL = 'backend/app/models/operations.py'
MIGRATION = 'backend/supabase/migrations/001_initial_schema.sql'
MAX_BYTES = 4 * 1024 * 1024


def source(root, rel):
    path = root / rel
    if any(p.is_symlink() for p in [path, *path.parents] if p != root and root in p.parents):
        raise ValueError('Symlinked source is unsupported')
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('Missing or oversized source: ' + rel)
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Oversized source')
    return raw


def orm_columns(raw):
    tree = ast.parse(raw)
    result = {}
    for table, name in TABLES.items():
        classes = [x for x in tree.body if isinstance(x, ast.ClassDef) and x.name == name]
        if len(classes) != 1:
            raise ValueError('Expected exactly one model: ' + name)
        cols = []
        table_names = []
        for node in classes[0].body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__tablename__' for t in node.targets):
                table_names.append(ast.literal_eval(node.value))
            if not isinstance(node, ast.AnnAssign) or not isinstance(node.target, ast.Name):
                continue
            val = node.value
            if not isinstance(val, ast.Call) or not isinstance(val.func, ast.Name) or val.func.id != 'mapped_column':
                continue
            if any(k.arg in ('name', None) for k in val.keywords):
                raise ValueError('Unsupported mapped column naming')
            col = val.args[0].value if val.args and isinstance(val.args[0], ast.Constant) and isinstance(val.args[0].value, str) else node.target.id
            cols.append(col)
        if table_names != [table] or not cols or len(cols) != len(set(cols)):
            raise ValueError('Unrecognized model column layout: ' + table)
        result[table] = sorted(cols)
    return result


def initial_columns(raw):
    # Intentionally limited to the checked-in initial migration's multiline,
    # unquoted CREATE TABLE format. Not a general SQL parser or migration replay.
    sql = raw.decode('utf-8-sig')
    result = {}
    for table in TABLES:
        matches = re.findall(r'^CREATE TABLE '+table+r'\s*\(\s*\n(.*?)^\);\s*$', sql, re.M | re.S | re.I)
        if len(matches) != 1:
            raise ValueError('Unrecognized initial CREATE TABLE: ' + table)
        cols = []
        for line in matches[0].splitlines():
            line = line.strip()
            if not line or line.startswith('--'):
                continue
            if re.match(r'^(UNIQUE|PRIMARY KEY|FOREIGN KEY|CHECK|CONSTRAINT)\b', line, re.I):
                continue
            match = re.match(r'^([a-z_][a-z0-9_]*)\s+(UUID|VARCHAR\(\d+\)|INTEGER|JSONB|TIMESTAMPTZ)\b', line, re.I)
            # VARCHAR ends in a non-word character; allow following space/comma.
            if not match:
                match = re.match(r'^([a-z_][a-z0-9_]*)\s+VARCHAR\(\d+\)(?=\s|,|$)', line, re.I)
            if not match:
                raise ValueError('Unsupported initial column declaration: ' + table)
            cols.append(match[1].lower())
        if not cols or len(cols) != len(set(cols)):
            raise ValueError('Invalid initial columns: ' + table)
        result[table] = sorted(cols)
    return result


def validate_identity(row):
    if dict(row) != {'db': 'bountycode_test', 'role': 'bountyops_test', 'host': '127.0.0.1', 'port': 5432, 'readonly': 'on'}:
        raise ValueError('Unexpected database identity or transaction mode')


async def live_columns(password):
    import asyncpg
    # Explicit arguments; never load application settings or connection URLs.
    conn = await asyncpg.connect(host='127.0.0.1', port=5432, database='bountycode_test',
                                 user='bountyops_test', password=password,
                                 timeout=5, command_timeout=10, ssl=False,
                                 server_settings={'application_name': 'bountyops_schema', 'statement_timeout': '10000'})
    try:
        async with conn.transaction(readonly=True, isolation='repeatable_read'):
            validate_identity(await conn.fetchrow('''SELECT current_database() AS db, current_user AS role,
                host(inet_server_addr()) AS host, inet_server_port() AS port,
                current_setting('transaction_read_only') AS readonly'''))
            rows = await conn.fetch('''SELECT table_name, column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = ANY($1::text[])
                ORDER BY table_name, column_name''', list(TABLES))
            return {table: sorted(r['column_name'] for r in rows if r['table_name'] == table) for table in TABLES}
    finally:
        await conn.close(timeout=5)


def compare(model, initial, live=None):
    result = {}
    for table in TABLES:
        m, s = set(model[table]), set(initial[table])
        row = {'orm': sorted(m), 'initial_sql': sorted(s), 'orm_only': sorted(m-s), 'initial_sql_only': sorted(s-m)}
        if live is not None:
            l = set(live[table])
            row.update(live=sorted(l), live_matches_orm=bool(l) and l == m,
                       live_matches_initial=bool(l) and l == s, live_missing=not l)
        result[table] = row
    return result


def audit(root, inspect_live=False):
    root = Path(root).resolve()
    inputs = {rel: source(root, rel) for rel in (MODEL, MIGRATION)}
    model, initial = orm_columns(inputs[MODEL]), initial_columns(inputs[MIGRATION])
    live = None
    issues = []
    if inspect_live:
        try:
            live = asyncio.run(live_columns(getpass.getpass('Local PostgreSQL test password: ')))
        except Exception as exc:
            issues.append('Live inspection failed: ' + type(exc).__name__)
    tables = compare(model, initial, live)
    if any(source(root, rel) != raw for rel, raw in inputs.items()):
        issues.append('Source changed during inspection')
    if live is not None and any(row['live_missing'] for row in tables.values()):
        issues.append('Expected public table missing or not visible')
    drift = any(row['orm_only'] or row['initial_sql_only'] or (live is not None and not row['live_matches_orm']) for row in tables.values())
    return {'schema': 'bountyops.schema-audit/v1', 'workspace': str(root),
            'status': 'INCOMPLETE' if issues else 'REVIEW_REQUIRED' if drift else 'NO_COLUMN_DIFFERENCES',
            'live_requested': inspect_live, 'tables': tables, 'issues': issues,
            'files': {rel: hashlib.sha256(raw).hexdigest() for rel, raw in inputs.items()},
            'release_authorized': False,
            'limitations': ['Two analytics tables only; column names only.', 'Initial migration only; later DDL not replayed.',
                            'Local public schema only; no production inspection.', 'Types, constraints, indexes, RLS and data not verified.']}
