from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

from .phone_numbers import normalize_phone_number


@dataclass(frozen=True)
class ImportRow:
    line_number: int
    phone_number: str
    code_url: str


@dataclass(frozen=True)
class SkippedImportRow:
    line_number: int
    raw_text: str
    reason: str


def parse_import_rows(import_text: str) -> tuple[list[ImportRow], list[SkippedImportRow]]:
    rows: list[ImportRow] = []
    skipped_rows: list[SkippedImportRow] = []

    for index, raw_line in enumerate(import_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        if "----" not in line:
            skipped_rows.append(SkippedImportRow(index, raw_line, "缺少分隔符 ----"))
            continue

        phone_text, code_url = (part.strip() for part in line.split("----", 1))
        phone_number = normalize_phone_number(phone_text)
        if phone_number is None:
            skipped_rows.append(SkippedImportRow(index, raw_line, "手机号格式不正确"))
            continue

        parsed_url = urlparse(code_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            skipped_rows.append(SkippedImportRow(index, raw_line, "提取网址必须是 http 或 https"))
            continue

        rows.append(ImportRow(index, phone_number, code_url))

    return rows, skipped_rows
