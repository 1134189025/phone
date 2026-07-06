from __future__ import annotations

import hmac
import secrets
import time
from hashlib import sha256

from fastapi import HTTPException, Request, Response, status


SESSION_COOKIE = "sms_session"
SESSION_MAX_AGE_SECONDS = 7 * 24 * 60 * 60


class SessionSigner:
    def __init__(self, secret: str):
        self.secret = secret.encode("utf-8")

    def issue(self) -> str:
        expires_at = str(int(time.time()) + SESSION_MAX_AGE_SECONDS)
        signature = hmac.new(self.secret, expires_at.encode("utf-8"), sha256).hexdigest()
        return f"{expires_at}.{signature}"

    def verify(self, token: str | None) -> bool:
        if not token or "." not in token:
            return False
        expires_at, signature = token.rsplit(".", 1)
        if not expires_at.isdigit() or int(expires_at) < int(time.time()):
            return False
        expected_signature = hmac.new(self.secret, expires_at.encode("utf-8"), sha256).hexdigest()
        return secrets.compare_digest(signature, expected_signature)


def set_session_cookie(response: Response, token: str, secure: bool) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=secure,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


async def require_auth(request: Request) -> None:
    signer: SessionSigner = request.app.state.session_signer
    if not signer.verify(request.cookies.get(SESSION_COOKIE)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
        )
