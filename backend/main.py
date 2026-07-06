from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware

from .auth import clear_session_cookie, require_auth, set_session_cookie, SessionSigner
from .database import Database
from .fetcher import VerificationFetcher
from .importing import parse_import_rows
from .phone_numbers import format_phone_number
from .poller import VerificationPoller
from .repository import PhoneRepository
from .schemas import AvailabilityRequest, ImportRequest, LoginRequest
from .settings import Settings, load_settings


def to_phone_payload(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "phoneNumber": format_phone_number(row["phone_number"]),
        "rawPhoneNumber": row["phone_number"],
        "codeUrl": row.get("code_url"),
        "status": row["status"],
        "createdAt": row.get("created_at"),
        "updatedAt": row.get("updated_at"),
        "lastCheckedAt": row.get("last_checked_at"),
        "lastError": row.get("last_error"),
        "latestCode": row.get("latest_code"),
        "rawText": row.get("raw_text"),
        "messageTime": row.get("message_time"),
        "fetchedAt": row.get("fetched_at"),
    }


def create_app(settings: Settings | None = None, start_poller: bool = True) -> FastAPI:
    app_settings = settings or load_settings()
    database = Database(app_settings.database_path)
    repository = PhoneRepository(database)
    fetcher = VerificationFetcher(repository, app_settings.request_timeout_seconds)
    poller = VerificationPoller(fetcher, app_settings.poll_interval_seconds)
    signer = SessionSigner(app_settings.session_secret)
    database.initialize()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.repository = repository
        application.state.fetcher = fetcher
        application.state.session_signer = signer
        application.state.settings = app_settings
        if start_poller:
            poller.start()
        try:
            yield
        finally:
            if start_poller:
                await poller.stop()

    app = FastAPI(title="私用接码管理网站", lifespan=lifespan)
    app.state.repository = repository
    app.state.fetcher = fetcher
    app.state.session_signer = signer
    app.state.settings = app_settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.frontend_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.post("/api/login")
    async def login(payload: LoginRequest, response: Response) -> dict[str, bool]:
        if not secrets.compare_digest(payload.password, app_settings.app_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="密码不正确",
            )
        set_session_cookie(response, signer.issue(), app_settings.cookie_secure)
        return {"authenticated": True}

    @app.post("/api/logout")
    async def logout(response: Response) -> dict[str, bool]:
        clear_session_cookie(response)
        return {"authenticated": False}

    @app.get("/api/session")
    async def session(_: None = Depends(require_auth)) -> dict[str, bool]:
        return {"authenticated": True}

    @app.get("/api/codes")
    async def codes(_: None = Depends(require_auth)) -> dict[str, Any]:
        return {"items": [to_phone_payload(row) for row in repository.list_codes()]}

    @app.get("/api/random-phone")
    async def random_phone(_: None = Depends(require_auth)) -> dict[str, Any]:
        row = repository.random_available_phone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="没有可用手机号",
            )
        return {
            "id": row["id"],
            "phoneNumber": format_phone_number(row["phone_number"]),
            "rawPhoneNumber": row["phone_number"],
        }

    @app.get("/api/phones")
    async def phones(_: None = Depends(require_auth)) -> dict[str, Any]:
        return {"items": [to_phone_payload(row) for row in repository.list_phones()]}

    @app.post("/api/phones/import")
    async def import_phones(
        payload: ImportRequest,
        _: None = Depends(require_auth),
    ) -> dict[str, Any]:
        rows, skipped_rows = parse_import_rows(payload.text)
        counts = repository.import_rows(rows)
        return {
            **counts,
            "skipped": [
                {
                    "lineNumber": row.line_number,
                    "rawText": row.raw_text,
                    "reason": row.reason,
                }
                for row in skipped_rows
            ],
        }

    @app.patch("/api/phones/{phone_id}/availability")
    async def set_phone_availability(
        phone_id: int,
        payload: AvailabilityRequest,
        _: None = Depends(require_auth),
    ) -> dict[str, Any]:
        row = repository.set_availability(phone_id, payload.available)
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="手机号不存在")
        return to_phone_payload(row)

    @app.post("/api/phones/{phone_id}/refresh")
    async def refresh_phone(
        phone_id: int,
        _: None = Depends(require_auth),
    ) -> dict[str, Any]:
        outcome = await fetcher.refresh_phone(phone_id)
        if outcome["status"] == "not_found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="手机号不存在")
        return outcome

    return app


app = create_app()
