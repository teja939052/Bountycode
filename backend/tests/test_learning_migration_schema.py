import re
from pathlib import Path

import pytest
from app.models import Base
from app.services.skill_taxonomy import all_canonical_ids
from scripts.verify_learning_migration_schema import CORE, local_dsn, missing_columns


def test_identity_seed_is_exact_taxonomy_difference():
    migrations = Path(__file__).resolve().parents[1] / "supabase/migrations"
    existing = (migrations / "20261206150000_seed_canonical_skill_identities.sql").read_text()
    complement = (migrations / "20270101144500_learning_evidence_schema_parity.sql").read_text()
    ids = lambda sql: re.findall(r"^\('([^']+)'", sql, re.M)
    old, new = ids(existing), ids(complement)
    assert len(old) == len(set(old)) and len(new) == len(set(new))
    assert set(old).isdisjoint(new)
    assert set(old) | set(new) == set(all_canonical_ids())
    assert "ON CONFLICT (name) DO NOTHING" in complement


@pytest.mark.parametrize("url", [
    "postgresql://test@remote.example/bountycode_migration_test",
    "postgresql://test@localhost/bountycode",
    "postgresql://test@localhost/bountycode_migration_test?sslmode=disable",
    "postgresql://test@localhost/bountycode_migration_test#x",
])
def test_migration_check_refuses_nonisolated_urls(url):
    with pytest.raises(ValueError):
        local_dsn(url)


def test_migration_check_reports_missing_table_and_identity_columns():
    actual = {table: set(Base.metadata.tables[table].columns.keys()) for table in CORE}
    assert missing_columns(actual) == {}
    actual.pop("bkt_observations")
    actual["learning_attempts"].remove("encounter_id")
    assert missing_columns(actual) == {
        "learning_attempts": ["encounter_id"],
        "bkt_observations": sorted(Base.metadata.tables["bkt_observations"].columns.keys()),
    }
