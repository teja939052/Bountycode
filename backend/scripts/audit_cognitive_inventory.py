"""Run against the intended staging database, not a production mutation."""
import argparse
import asyncio
import json

async def run():
    from app.database import get_session_factory
    from app.services.cognitive_inventory import audit_live
    async with get_session_factory()() as session:
        return await audit_live(session)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-staging",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(asyncio.run(run()),indent=2))

if __name__=="__main__":
    main()
