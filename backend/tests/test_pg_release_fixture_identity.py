"""Unit coverage for the Supabase migration-history identity contract."""

from tests.pg_release_fixture import migration_versions, normalize_migration_version


def test_migration_versions_use_supabase_prefixes_without_collisions():
    versions = migration_versions()

    assert versions
    assert len(versions) == len(set(versions))
    assert versions[:3] == ["001", "002", "003"]
    assert versions[-1] == "20261226143000"


def test_migration_history_accepts_cli_and_legacy_fixture_values():
    assert normalize_migration_version("001") == "001"
    assert normalize_migration_version("001_initial_schema") == "001"
    assert normalize_migration_version("20261226143000_learning_cycle_release_schema") == "20261226143000"
