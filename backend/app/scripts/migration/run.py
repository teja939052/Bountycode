"""Read-only audit of historical source exports.

No database connection, no import writes, no synthetic zero-count success.
Historical transformations and writers are retained for review, not executed.
"""
import argparse
import asyncio
import json
from app.scripts.migration.reader import ExportReader

# Explicit historical source manifest. Empty exports must be explicit files.
DOMAIN_COLLECTIONS = {
    "identity": ["users"],
    "gamification": ["gamification"],
    "gamification_events": ["gamification_events"],
    "skills": ["skill_graphs"],
    "learning_attempts": ["learning_events"],
    "coding_submissions": ["coding_challenges","submissions"],
    "assessment_attempts": ["aptitude_tests","company_mock_tests"],
    "oa_sessions": ["oa_sessions"],
    "interviews": ["interviews","interview_bookings","interview_chat_sessions"],
    "career_profiles": ["career_profiles"],
    "resumes": ["resumes"],
    "payments": ["payments"],
    "repair_missions": ["repair_missions"],
    "srs_cards": ["srs_cards"],
    "analytics": ["analytics_events","analytics_rollups"],
    "audit_logs": ["audit_logs"],
    "coupons": ["coupons"],
}


async def audit_exports(source_dir: str, domain: str | None = None) -> dict:
    reader = ExportReader(source_dir)
    await reader.connect()
    try:
        domains = [domain] if domain else list(DOMAIN_COLLECTIONS)
        results = {}
        for name in domains:
            if name not in DOMAIN_COLLECTIONS:
                raise ValueError("Unknown historical domain")
            results[name] = {source: await reader.collection_count(source)
                             for source in DOMAIN_COLLECTIONS[name]}
        return {"mode":"read_only_source_inventory","domains":results,
                "target_reconciled":False,"writes":0}
    finally:
        await reader.disconnect()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    run = sub.add_parser("run")
    run.add_argument("--source-dir",required=True)
    run.add_argument("--dry-run",action="store_true",required=True)
    run.add_argument("--domain",choices=sorted(DOMAIN_COLLECTIONS))
    run.add_argument("--all",action="store_true")
    args=parser.parse_args()
    if args.domain and args.all:
        parser.error("Choose a single domain or all domains")
    print(json.dumps(asyncio.run(audit_exports(args.source_dir,args.domain)),indent=2))
