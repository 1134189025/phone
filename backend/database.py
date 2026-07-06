from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Database:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA journal_mode = WAL")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS phones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_number TEXT NOT NULL UNIQUE,
                    code_url TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'available'
                        CHECK (status IN ('available', 'unavailable')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_checked_at TEXT,
                    last_error TEXT
                );

                CREATE TABLE IF NOT EXISTS verification_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone_id INTEGER NOT NULL,
                    code TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    message_time TEXT,
                    fetched_at TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    FOREIGN KEY (phone_id) REFERENCES phones(id) ON DELETE CASCADE,
                    UNIQUE (phone_id, content_hash)
                );

                CREATE INDEX IF NOT EXISTS idx_messages_phone_latest
                    ON verification_messages(phone_id, fetched_at DESC, id DESC);
                """
            )
