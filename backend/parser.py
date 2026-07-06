from __future__ import annotations

import html
import re
from dataclasses import dataclass


CODE_PATTERNS = (
    re.compile(r"(?:验证代码|验证码|校验码)\s*(?:是|为|:|：)?\s*([A-Za-z0-9*]{4,12})", re.I),
    re.compile(r"(?:code|verification code)\s*(?:is|:|：)?\s*([A-Za-z0-9*]{4,12})", re.I),
)
FALLBACK_DIGIT_RE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")
BRACKET_TIME_RE = re.compile(r"[【\[]\s*([^】\]]{6,32})\s*[】\]]")
TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class ParsedVerificationMessage:
    code: str
    raw_text: str
    message_time: str | None


def text_from_response(response_text: str) -> str:
    with_breaks = re.sub(r"<\s*br\s*/?\s*>", "\n", response_text, flags=re.I)
    without_tags = TAG_RE.sub(" ", with_breaks)
    decoded = html.unescape(without_tags)
    return WHITESPACE_RE.sub(" ", decoded).strip()


def parse_verification_message(response_text: str) -> ParsedVerificationMessage | None:
    raw_text = text_from_response(response_text)
    if not raw_text:
        return None

    code = None
    for pattern in CODE_PATTERNS:
        match = pattern.search(raw_text)
        if match:
            code = match.group(1)
            break

    if code is None:
        digit_matches = [match.group(1) for match in FALLBACK_DIGIT_RE.finditer(raw_text)]
        useful_digits = [digits for digits in digit_matches if not digits.startswith(("202", "201"))]
        code = useful_digits[-1] if useful_digits else None

    if code is None:
        return None

    time_match = BRACKET_TIME_RE.search(raw_text)
    return ParsedVerificationMessage(
        code=code,
        raw_text=raw_text,
        message_time=time_match.group(1).strip() if time_match else None,
    )
