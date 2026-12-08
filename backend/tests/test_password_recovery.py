"""Recovery regressions with mocked provider and persistence; no live email or DB."""
import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response
from app.routes import auth


def req(cookie="", origin="https://preview.example", query="", method="POST"):
    return Request({"type":"http","method":method,"path":"/api/v1/auth/reset-password",
                    "query_string":query.encode(),
                    "headers":[(b"cookie",cookie.encode()),(b"origin",origin.encode())]})


@pytest.fixture
def account(monkeypatch):
    user=SimpleNamespace(id=uuid4(),email="owner@gmail.com",name="Owner",google_id=None,
        reset_token=None,reset_token_expires=None,refresh_jti="old-session",email_verified=False)
    monkeypatch.setattr(auth.settings,"ADMIN_USER_ID",str(user.id))
    monkeypatch.setattr(auth.settings,"ADMIN_EMAILS",user.email)
    monkeypatch.setattr(auth.settings,"CORS_ORIGINS","https://preview.example")
    monkeypatch.setattr(auth.settings,"APP_ENVIRONMENT","production")
    monkeypatch.setattr(auth.settings,"GOOGLE_CLIENT_ID","test-client")
    monkeypatch.setattr(auth.settings,"GOOGLE_CLIENT_SECRET","test-secret")
    monkeypatch.setattr(auth.settings,"GOOGLE_REDIRECT_URI","https://preview.example/api/v1/auth/google/callback")
    return user


def setup_service(monkeypatch, user):
    async def store(uid, token, expiry):
        user.reset_token=token
        user.reset_token_expires=expiry
    async def update(uid, values):
        for key,value in values.items():
            setattr(user,key,value)
        return user
    service=SimpleNamespace(get_user_by_email_for_update=AsyncMock(return_value=user),
        get_user_by_google_id=AsyncMock(return_value=None),set_reset_token=AsyncMock(side_effect=store),
        update_user=AsyncMock(side_effect=update))
    monkeypatch.setattr(auth,"PostgresAuthService",lambda session:service)
    monkeypatch.setattr(auth,"hash_password",lambda password:"test-hash")
    monkeypatch.setattr(auth,"log_audit",AsyncMock())
    return service


@pytest.mark.asyncio
async def test_forgot_password_missing_provider_is_not_fake_success(monkeypatch):
    monkeypatch.setattr(auth,"recovery_mail_configured",lambda:False)
    with pytest.raises(HTTPException) as exc:
        await auth.forgot_password(auth.ForgotPasswordRequest(email="student@example.com"),Response(),AsyncMock())
    assert exc.value.status_code==503


@pytest.mark.asyncio
async def test_mail_reset_digest_cooldown_and_replay(monkeypatch,account):
    service=setup_service(monkeypatch,account)
    monkeypatch.setattr(auth,"recovery_mail_configured",lambda:True)
    monkeypatch.setattr(auth,"send_email",AsyncMock(return_value=True))
    monkeypatch.setattr(auth.secrets,"token_urlsafe",lambda _: "mail-token")
    session=AsyncMock()
    data=auth.ForgotPasswordRequest(email=account.email)
    await auth.forgot_password(data,Response(),session)
    assert account.reset_token==hashlib.sha256(b"mail-token").hexdigest()
    assert "/reset-password#token=mail-token" in auth.send_email.call_args.args[2]
    await auth.forgot_password(data,Response(),session)
    auth.send_email.assert_awaited_once()
    reset=auth.ResetPasswordRequest(email=account.email,token="mail-token",new_password="NewPassword123!")
    await auth.reset_password(reset,req(),Response(),session)
    assert account.reset_token is None and account.refresh_jti is None
    assert account.email_verified is True
    with pytest.raises(HTTPException) as exc:
        await auth.reset_password(reset,req(),Response(),session)
    assert exc.value.status_code==400
    service.update_user.assert_awaited_once()


@pytest.mark.asyncio
async def test_failed_email_never_stores_reset_token(monkeypatch,account):
    service=setup_service(monkeypatch,account)
    monkeypatch.setattr(auth,"recovery_mail_configured",lambda:True)
    monkeypatch.setattr(auth,"send_email",AsyncMock(return_value=False))
    await auth.forgot_password(auth.ForgotPasswordRequest(email=account.email),Response(),AsyncMock())
    service.set_reset_token.assert_not_awaited()


@pytest.mark.parametrize("kind",["expired","naive","wrong_token","wrong_origin","wrong_owner","raw_owner_token"])
@pytest.mark.asyncio
async def test_reject_invalid_owner_reset(monkeypatch,account,kind):
    service=setup_service(monkeypatch,account)
    account.reset_token="owner:"+hashlib.sha256(b"cookie-token").hexdigest()
    account.reset_token_expires=datetime.now(timezone.utc)+timedelta(minutes=10)
    origin="https://preview.example"
    cookie=auth._RESET_COOKIE+"=cookie-token"
    token=""
    if kind=="expired":account.reset_token_expires=datetime.now(timezone.utc)-timedelta(seconds=1)
    if kind=="naive":account.reset_token_expires=account.reset_token_expires.replace(tzinfo=None)
    if kind=="wrong_token":cookie=auth._RESET_COOKIE+"=wrong"
    if kind=="wrong_origin":origin="https://other.example"
    if kind=="wrong_owner":monkeypatch.setattr(auth.settings,"ADMIN_USER_ID",str(uuid4()))
    if kind=="raw_owner_token":token="cookie-token"
    with pytest.raises(HTTPException) as exc:
        await auth.reset_password(auth.ResetPasswordRequest(email=account.email,token=token,new_password="NewPassword123!"),
                                  req(cookie,origin),Response(),AsyncMock())
    assert exc.value.status_code==400
    service.update_user.assert_not_awaited()


@pytest.mark.parametrize("verified,provider_email,expected",[
    (True,"owner@gmail.com","/reset-password?mode=owner"),
    (False,"owner@gmail.com","recovery=unverified_email"),
    (True,"different@gmail.com","recovery=wrong_google_account"),
])
@pytest.mark.asyncio
async def test_google_recovery_requires_verified_pinned_account(monkeypatch,account,verified,provider_email,expected):
    service=setup_service(monkeypatch,account)
    # Real lookup would return no account for a different email.
    service.get_user_by_email_for_update.side_effect=lambda email: account if email==account.email else None
    start=await auth.google_recover_owner()
    cookie=start.headers["set-cookie"].split(";",1)[0]
    params=parse_qs(urlparse(start.headers["location"]).query)
    def reply(data):
        return SimpleNamespace(json=lambda:data,raise_for_status=lambda:None)
    client=SimpleNamespace(post=AsyncMock(return_value=reply({"access_token":"fake"})),
        get=AsyncMock(return_value=reply({"sub":"subject","email":provider_email,"email_verified":verified})))
    context=AsyncMock()
    context.__aenter__.return_value=client
    monkeypatch.setattr(auth.httpx,"AsyncClient",lambda **kwargs:context)
    session=AsyncMock()
    callback=await auth.google_callback(req(cookie,query="code=fake&state="+params["state"][0],method="GET"),session)
    assert callback.headers["location"].endswith(expected)
    assert account.email_verified is False
    service.update_user.assert_not_awaited()
    if expected.startswith("/reset-password"):
        assert account.reset_token.startswith("owner:")
        cookies=[v.decode() for k,v in callback.raw_headers if k==b"set-cookie"]
        recovery=next(c for c in cookies if c.startswith(auth._RESET_COOKIE+"="))
        assert "HttpOnly" in recovery and "Secure" in recovery and "SameSite=strict" in recovery
        assert not any(c.startswith("pp_token=") for c in cookies)
        await auth.reset_password(auth.ResetPasswordRequest(email=account.email,new_password="NewPassword123!"),
                                  req(recovery.split(";",1)[0]),Response(),session)
        assert account.email_verified is True and account.refresh_jti is None and account.reset_token is None
    else:
        service.set_reset_token.assert_not_awaited()


def test_recovery_cookie_tamper_and_expiry():
    value="state.verifier.recovery.2000"
    signed=(value+"."+auth._owner_oauth_signature(value)).split(".")
    assert auth._recovery_transaction(signed,1999)
    assert not auth._recovery_transaction(signed,2000)
    signed[0]="tampered"
    assert not auth._recovery_transaction(signed,1999)
