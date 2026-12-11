import base64
import hashlib
import hmac
import time
from datetime import date
from typing import Literal

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.errors import AppError
from app.report import build_report, report_csv

SESSION_SECONDS = 8 * 3600
LOGIN_LIMIT = "5/minute"  # per IP: slows down password guessing
_UNAUTH = AppError(401, "UNAUTHORIZED", "Token admin tidak valid.")


class LoginIn(BaseModel):
    password: str = Field(max_length=200)


def _sign(secret: str, exp: int) -> str:
    return hmac.new(secret.encode(), f"admin-session:{exp}".encode(), hashlib.sha256).hexdigest()


def make_session(secret: str, now: float | None = None) -> str:
    """F-11. Stateless session: `<exp>.<hmac>`, signed with ADMIN_TOKEN, so rotating ADMIN_TOKEN logs everyone out."""
    exp = int((now if now is not None else time.time()) + SESSION_SECONDS)
    return base64.urlsafe_b64encode(f"{exp}.{_sign(secret, exp)}".encode()).decode()


def valid_session(secret: str, token: str, now: float | None = None) -> bool:
    try:
        exp_s, sig = base64.urlsafe_b64decode(token.encode()).decode().split(".", 1)
        exp = int(exp_s)
    except ValueError:  # malformed token (bad base64, bad utf-8, missing dot, non-int expiry)
        return False
    return exp > (now if now is not None else time.time()) and hmac.compare_digest(sig, _sign(secret, exp))


def require_admin(request: Request, x_admin_token: str | None, authorization: str | None) -> None:
    """Accepts the raw `X-Admin-Token` (SRS §4.5, scripts/curl) or a login session as `Authorization: Bearer`.
    An empty ADMIN_TOKEN closes every admin endpoint."""
    secret = request.app.state.settings.ADMIN_TOKEN
    if not secret:
        raise _UNAUTH
    if x_admin_token and hmac.compare_digest(x_admin_token, secret):
        return
    if authorization and authorization.lower().startswith("bearer ") and valid_session(secret, authorization[7:].strip()):
        return
    raise _UNAUTH


def build_router(limiter) -> APIRouter:
    router = APIRouter()

    @router.post("/admin/login")
    @limiter.limit(LOGIN_LIMIT)
    def login(request: Request, body: LoginIn):
        """F-11. Password = ADMIN_TOKEN. Wrong password and closed admin give the same 401."""
        secret = request.app.state.settings.ADMIN_TOKEN
        if not secret or not hmac.compare_digest(body.password, secret):
            raise AppError(401, "UNAUTHORIZED", "Kata sandi admin salah.")
        return {"token": make_session(secret), "expires_in": SESSION_SECONDS}

    @router.get("/admin/report")
    def report(request: Request, from_: date | None = Query(None, alias="from"), to: date | None = None,
               format: Literal["json", "csv"] = "json", x_admin_token: str | None = Header(None),
               authorization: str | None = Header(None)):
        """F-10."""
        require_admin(request, x_admin_token, authorization)
        with Session(request.app.state.engine) as db:
            if format == "csv":
                return Response(report_csv(db, from_, to), media_type="text/csv")
            return build_report(db, from_, to)

    return router
