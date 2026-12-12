import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
from bountyops_schema import audit, compare, initial_columns, orm_columns, validate_identity, MODEL, MIGRATION

MODELS = b'''class AnalyticsEvent(Base):
    __tablename__ = 'analytics_events'
    id: Mapped[UUID] = mapped_column(PG_UUID())
    event_type: Mapped[str] = mapped_column(String(50))
class AnalyticsRollup(Base):
    __tablename__ = 'analytics_rollups'
    id: Mapped[UUID] = mapped_column(PG_UUID())
    metric_name: Mapped[str] = mapped_column(String(100))
'''
SQL = b'''CREATE TABLE analytics_events (
    id UUID PRIMARY KEY,
    event VARCHAR(100) NOT NULL
);
CREATE TABLE analytics_rollups (
    id UUID PRIMARY KEY,
    bucket VARCHAR(100) NOT NULL,
    UNIQUE(bucket, id)
);
'''

class SchemaAuditTests(unittest.TestCase):
    def test_model_inventory(self):
        self.assertEqual(orm_columns(MODELS)['analytics_events'], ['event_type', 'id'])

    def test_initial_sql_inventory(self):
        self.assertEqual(initial_columns(SQL)['analytics_rollups'], ['bucket', 'id'])

    def test_missing_table_rejected(self):
        with self.assertRaises(ValueError):
            initial_columns(b'CREATE TABLE analytics_events (\n id UUID\n);')

    def test_unrecognized_column_rejected(self):
        with self.assertRaises(ValueError):
            initial_columns(SQL.replace(b'id UUID', b'id weirdtype'))

    def test_identity_guard(self):
        row = dict(db='bountycode_test', role='bountyops_test', host='127.0.0.1', port=5432, readonly='on')
        validate_identity(row)
        for key, value in [('db','postgres'), ('role','postgres'), ('host','127.0.0.1/32'), ('port',5433), ('readonly','off')]:
            with self.assertRaises(ValueError):
                validate_identity({**row, key:value})

    def test_live_comparison(self):
        m,s = orm_columns(MODELS), initial_columns(SQL)
        row = compare(m,s,m)['analytics_events']
        self.assertTrue(row['live_matches_orm'])
        self.assertFalse(row['live_matches_initial'])
        self.assertEqual(row['orm_only'], ['event_type'])
        self.assertEqual(row['initial_sql_only'], ['event'])

    def test_audit_read_only_and_live_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for rel, raw in [(MODEL,MODELS),(MIGRATION,SQL)]:
                p=root/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(raw)
            self.assertEqual(audit(root)['status'], 'REVIEW_REQUIRED')
            with patch('bountyops_schema.getpass.getpass', return_value='test'), patch('bountyops_schema.live_columns', new=AsyncMock(side_effect=RuntimeError('secret'))):
                report=audit(root,True)
            self.assertEqual(report['status'],'INCOMPLETE')
            self.assertNotIn('secret',str(report))
            self.assertEqual((root/MODEL).read_bytes(), MODELS)
            self.assertEqual((root/MIGRATION).read_bytes(), SQL)
