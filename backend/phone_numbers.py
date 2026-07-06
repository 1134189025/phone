from __future__ import annotations

import re


PHONE_RE = re.compile(r"^\d{5,20}$")


def normalize_phone_number(phone_text: str) -> str | None:
    digits = re.sub(r"[\s()+-]", "", phone_text)
    if not PHONE_RE.fullmatch(digits):
        return None
    return digits


def format_phone_number(phone_number: str) -> str:
    if not PHONE_RE.fullmatch(phone_number) or len(phone_number) < 2:
        return phone_number
    return f"+{phone_number[0]} {phone_number[1:]}"
