from __future__ import annotations

import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from fastapi.testclient import TestClient

from backend.database import Database
from backend.importing import parse_import_rows
from backend.main import create_app
from backend.parser import parse_verification_message
from backend.repository import PhoneRepository
from backend.settings import Settings


def make_settings(database_path: Path) -> Settings:
    return Settings(
        app_password="test-password",
        session_secret="test-secret-that-is-long-enough",
        database_path=database_path,
        poll_interval_seconds=60,
        request_timeout_seconds=2,
        frontend_origins=("http://localhost:5173",),
    )


def authenticated_client(database_path: Path) -> TestClient:
    client = TestClient(create_app(make_settings(database_path), start_poller=False))
    response = client.post("/api/login", json={"password": "test-password"})
    assert response.status_code == 200
    return client


def test_parse_import_rows_accepts_expected_format() -> None:
    rows, skipped = parse_import_rows(
        "13185167992----https://fucheng.dpdns.org/newApi/iuLyLqjs\nbad"
    )

    assert rows[0].phone_number == "13185167992"
    assert rows[0].code_url == "https://fucheng.dpdns.org/newApi/iuLyLqjs"
    assert skipped[0].reason == "缺少分隔符 ----"


def test_parse_import_rows_normalizes_display_style_number() -> None:
    rows, skipped = parse_import_rows("+1 3185167992----https://example.com/code")

    assert rows[0].phone_number == "13185167992"
    assert skipped == []


def test_parse_verification_message_extracts_openai_code() -> None:
    message = parse_verification_message("【2026-7-6 7:30】您的 OpenAI 验证代码是：123456")

    assert message is not None
    assert message.code == "123456"
    assert message.message_time == "2026-7-6 7:30"


def test_duplicate_import_updates_existing_phone(tmp_path: Path) -> None:
    database = Database(tmp_path / "app.db")
    database.initialize()
    repository = PhoneRepository(database)
    first_rows, _ = parse_import_rows("13185167992----https://example.com/a")
    second_rows, _ = parse_import_rows("13185167992----https://example.com/b")

    assert repository.import_rows(first_rows) == {"imported": 1, "updated": 0}
    assert repository.import_rows(second_rows) == {"imported": 0, "updated": 1}
    phones = repository.list_phones()

    assert len(phones) == 1
    assert phones[0]["code_url"] == "https://example.com/b"
    assert phones[0]["status"] == "available"


def test_random_phone_ignores_unavailable_numbers(tmp_path: Path) -> None:
    client = authenticated_client(tmp_path / "app.db")
    client.post(
        "/api/phones/import",
        json={"text": "13185167992----https://example.com/a\n13185167993----https://example.com/b"},
    )
    phones = client.get("/api/phones").json()["items"]
    unavailable_id = next(phone["id"] for phone in phones if phone["rawPhoneNumber"] == "13185167992")
    client.patch(f"/api/phones/{unavailable_id}/availability", json={"available": False})

    numbers = {
        client.get("/api/random-phone").json()["phoneNumber"]
        for _ in range(10)
    }

    assert numbers == {"+1 3185167993"}


def test_api_formats_phone_number_for_display_and_copy(tmp_path: Path) -> None:
    client = authenticated_client(tmp_path / "app.db")
    client.post(
        "/api/phones/import",
        json={"text": "13185167992----https://example.com/a"},
    )

    phone = client.get("/api/phones").json()["items"][0]

    assert phone["phoneNumber"] == "+1 3185167992"
    assert phone["rawPhoneNumber"] == "13185167992"


def test_api_requires_login(tmp_path: Path) -> None:
    client = TestClient(create_app(make_settings(tmp_path / "app.db"), start_poller=False))

    assert client.get("/api/codes").status_code == 401
    assert client.post("/api/login", json={"password": "test-password"}).status_code == 200
    assert client.get("/api/codes").status_code == 200


class VerificationHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = "【2026-7-6 7:30】您的 OpenAI 验证代码是：654321".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def test_manual_refresh_fetches_from_local_http_server(tmp_path: Path) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), VerificationHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = authenticated_client(tmp_path / "app.db")

    try:
        url = f"http://127.0.0.1:{server.server_port}/code"
        client.post("/api/phones/import", json={"text": f"13185167992----{url}"})
        phone_id = client.get("/api/phones").json()["items"][0]["id"]

        response = client.post(f"/api/phones/{phone_id}/refresh")
        codes = client.get("/api/codes").json()["items"]

        assert response.status_code == 200
        assert codes[0]["latestCode"] == "654321"
        assert codes[0]["lastError"] is None
    finally:
        server.shutdown()
        server.server_close()
