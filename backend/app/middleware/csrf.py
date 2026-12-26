"""Browser cookie request boundary, independent of the Cloudflare proxy."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.config import get_settings


class CookieOriginMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.method not in {"GET", "HEAD", "OPTIONS"} and request.url.path.startswith("/api/"):
            settings = get_settings()
            origin = request.headers.get("origin")
            allowed = {o.strip().rstrip("/") for o in settings.CORS_ORIGINS.split(",") if o.strip() and o.strip() != "*"}
            has_session = any(k in request.cookies for k in ("pp_token", "pp_refresh_token", "bc_google_oauth", "bc_owner_recovery"))
            cross_site = request.headers.get("sec-fetch-site") == "cross-site"
            if cross_site or (origin is not None and origin not in allowed) or (
                has_session and not origin and settings.APP_ENVIRONMENT.lower() == "production"
            ):
                return JSONResponse({"detail": "Request origin not permitted"}, status_code=403,
                                    headers={"Cache-Control": "no-store"})
        return await call_next(request)
