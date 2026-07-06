from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    app_password: str
    session_secret: str
    database_path: Path
    poll_interval_seconds: float
    request_timeout_seconds: float
    frontend_origins: tuple[str, ...]
    cookie_secure: bool = False


def load_settings() -> Settings:
    load_dotenv()

    app_password = os.getenv("APP_PASSWORD", "").strip()
    if not app_password:
        raise RuntimeError("请先在 .env 中设置 APP_PASSWORD。")

    session_secret = os.getenv("SESSION_SECRET", "").strip()
    if not session_secret:
        raise RuntimeError("请先在 .env 中设置 SESSION_SECRET。")

    database_path = Path(os.getenv("DATABASE_PATH", "backend/app.db")).expanduser()
    frontend_origins = tuple(
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    )

    return Settings(
        app_password=app_password,
        session_secret=session_secret,
        database_path=database_path,
        poll_interval_seconds=float(os.getenv("POLL_INTERVAL_SECONDS", "8")),
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "6")),
        frontend_origins=frontend_origins,
        cookie_secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    )
