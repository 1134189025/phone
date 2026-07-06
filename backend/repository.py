from __future__ import annotations

import hashlib
import random
from datetime import datetime, timezone
from typing import Any

from .database import Database
from .importing import ImportRow
from .parser import ParsedVerificationMessage


AVAILABLE = "available"
UNAVAILABLE = "unavailable"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class PhoneRepository:
    def __init__(self, database: Database):
        self.database = database

    def import_rows(self, rows: list[ImportRow]) -> dict[str, int]:
        imported = 0
        updated = 0
        now = utc_now()

        with self.database.connect() as connection:
            for row in rows:
                existing = connection.execute(
                    "SELECT id FROM phones WHERE phone_number = ?",
                    (row.phone_number,),
                ).fetchone()
                if existing:
                    connection.execute(
                        """
                        UPDATE phones
                        SET code_url = ?, status = ?, updated_at = ?, last_error = NULL
                        WHERE id = ?
                        """,
                        (row.code_url, AVAILABLE, now, existing["id"]),
                    )
                    updated += 1
                else:
                    connection.execute(
                        """
                        INSERT INTO phones
                            (phone_number, code_url, status, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (row.phone_number, row.code_url, AVAILABLE, now, now),
                    )
                    imported += 1

        return {"imported": imported, "updated": updated}

    def list_available_fetch_targets(self) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, phone_number, code_url
                FROM phones
                WHERE status = ?
                ORDER BY id ASC
                """,
                (AVAILABLE,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_fetch_target(self, phone_id: int) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT id, phone_number, code_url
                FROM phones
                WHERE id = ?
                """,
                (phone_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_codes(self) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    phones.id,
                    phones.phone_number,
                    phones.status,
                    phones.last_checked_at,
                    phones.last_error,
                    latest.code AS latest_code,
                    latest.raw_text,
                    latest.message_time,
                    latest.fetched_at
                FROM phones
                LEFT JOIN verification_messages AS latest
                    ON latest.id = (
                        SELECT id
                        FROM verification_messages
                        WHERE phone_id = phones.id
                        ORDER BY fetched_at DESC, id DESC
                        LIMIT 1
                    )
                ORDER BY phones.status ASC, phones.id ASC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def list_phones(self) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    phones.id,
                    phones.phone_number,
                    phones.code_url,
                    phones.status,
                    phones.created_at,
                    phones.updated_at,
                    phones.last_checked_at,
                    phones.last_error,
                    latest.code AS latest_code,
                    latest.message_time,
                    latest.fetched_at
                FROM phones
                LEFT JOIN verification_messages AS latest
                    ON latest.id = (
                        SELECT id
                        FROM verification_messages
                        WHERE phone_id = phones.id
                        ORDER BY fetched_at DESC, id DESC
                        LIMIT 1
                    )
                ORDER BY phones.id DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def random_available_phone(self) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, phone_number
                FROM phones
                WHERE status = ?
                """,
                (AVAILABLE,),
            ).fetchall()
            if not rows:
                return None
            return dict(random.choice(rows))

    def set_availability(self, phone_id: int, available: bool) -> dict[str, Any] | None:
        status = AVAILABLE if available else UNAVAILABLE
        now = utc_now()
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT id FROM phones WHERE id = ?",
                (phone_id,),
            ).fetchone()
            if row is None:
                return None

            connection.execute(
                """
                UPDATE phones
                SET status = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, now, phone_id),
            )
            updated = connection.execute(
                """
                SELECT id, phone_number, code_url, status, updated_at
                FROM phones
                WHERE id = ?
                """,
                (phone_id,),
            ).fetchone()
            return dict(updated)

    def record_fetch_error(self, phone_id: int, error_message: str) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE phones
                SET last_checked_at = ?, last_error = ?
                WHERE id = ?
                """,
                (utc_now(), error_message[:240], phone_id),
            )

    def record_verification_message(
        self,
        phone_id: int,
        parsed_message: ParsedVerificationMessage,
    ) -> None:
        fetched_at = utc_now()
        content_hash = hashlib.sha256(
            f"{parsed_message.code}|{parsed_message.raw_text}".encode("utf-8")
        ).hexdigest()

        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO verification_messages
                    (phone_id, code, raw_text, message_time, fetched_at, content_hash)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    phone_id,
                    parsed_message.code,
                    parsed_message.raw_text,
                    parsed_message.message_time,
                    fetched_at,
                    content_hash,
                ),
            )
            connection.execute(
                """
                UPDATE phones
                SET last_checked_at = ?, last_error = NULL
                WHERE id = ?
                """,
                (fetched_at, phone_id),
            )
