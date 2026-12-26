"""Founder analytics integration: actual PostgreSQL, isolated schema, both layouts."""
import os
from urllib.parse import urlsplit
from uuid import uuid4
from datetime import datetime, timezone
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.database import get_session
from app.middleware.auth import get_current_user
from app.routes import analytics_admin
from app.services.founder_analytics import clean_page, founder_overview, record_page


def test_page_privacy():
    assert clean_page("/prepare", "companies") == "/prepare/companies"
    assert clean_page("/lessons/private-id?token=secret") == "/lessons"
    assert clean_page("/reset-password/secret") is None
    assert clean_page("/admin") is None
    assert clean_page("//example.com") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy", [True, False])
async def test_real_analytics_and_admin_boundary(legacy):
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    assert parsed.hostname in {"127.0.0.1", "localhost"} and parsed.path == "/bountycode_test", "isolated local test DB required"
    engine = create_async_engine(url)
    schema = "founder_" + uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin() as outer:
                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema))
                await conn.execute(text("CREATE TABLE users(id uuid primary key, created_at timestamptz not null, email_verified boolean not null, plan text not null)"))
                await conn.execute(text("CREATE TABLE learning_attempts(user_id uuid, created_at timestamptz, activity_type text)"))
                if legacy:
                    ddl = "CREATE TABLE analytics_events(event text not null, path text, user_id uuid, meta jsonb not null, timestamp timestamptz, date text, hour integer)"
                else:
                    ddl = "CREATE TABLE analytics_events(event_type text not null, user_id uuid, properties jsonb not null, created_at timestamptz)"
                await conn.execute(text(ddl))
                uid = uuid4()
                await conn.execute(text("INSERT INTO users VALUES (:uid,now(),true,'free')"), {"uid":uid})
                await conn.execute(text("INSERT INTO learning_attempts VALUES (:uid,now(),'practice')"), {"uid":uid})
                factory = async_sessionmaker(bind=conn,expire_on_commit=False,join_transaction_mode="create_savepoint")
                async def session():
                    async with factory() as db:
                        yield db
                        await db.commit()
                app=FastAPI()
                app.include_router(analytics_admin.router)
                app.dependency_overrides[get_session]=session
                base="/api/v1/analytics/admin"
                async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as client:
                    async def student(): return {"id":str(uid),"is_admin":False}
                    app.dependency_overrides[get_current_user]=student
                    assert (await client.get(base+"/overview")).status_code==403
                    assert (await client.post(base+"/track",json={"path":"/admin/private"})).json()["recorded"] is False
                    assert (await client.post(base+"/track",json={"path":"/prepare","area":"companies"},headers={"Sec-GPC":"1"})).json()["recorded"] is False
                    assert (await client.post(base+"/track",json={"path":"/prepare","area":"companies","device":"mobile","source":"search"},headers={"X-Bounty-Country":"IN"})).json()["recorded"] is True
                    async with factory() as db:
                        await record_page(db,path="/dashboard",user_id=uid,device="desktop",source="internal",country="IN")
                        await db.commit()
                    async def admin(): return {"id":str(uid),"is_admin":True,"role":"admin"}
                    app.dependency_overrides[get_current_user]=admin
                    response=await client.get(base+"/overview?days=7")
                    assert response.status_code==200,response.text
                    assert response.headers["cache-control"]=="private, no-store"
                    data=response.json()
                    assert data["metrics"]["registered_users"]==1
                    assert data["metrics"]["page_views"]==2
                    assert data["metrics"]["anonymous_views"]==1
                    assert data["metrics"]["active_registered"]==1
                    assert data["metrics"]["learning_attempts"]==1
                    assert {x["label"] for x in data["pages"]}=={"/dashboard","/prepare/companies"}
                    assert data["countries"]==[{"label":"IN","views":2}]
                    assert len(data["daily"])==7
                    assert (await client.get(base+"/overview?days=999")).status_code==422
                await outer.rollback()
    finally:
        await engine.dispose()
