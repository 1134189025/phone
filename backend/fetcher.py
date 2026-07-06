from __future__ import annotations

import asyncio
from typing import Any

import httpx

from .parser import parse_verification_message
from .repository import PhoneRepository


class VerificationFetcher:
    def __init__(self, repository: PhoneRepository, request_timeout_seconds: float):
        self.repository = repository
        self.request_timeout_seconds = request_timeout_seconds
        self._refresh_lock = asyncio.Lock()

    async def refresh_phone(self, phone_id: int) -> dict[str, Any]:
        target = self.repository.get_fetch_target(phone_id)
        if target is None:
            return {"status": "not_found"}
        return await self._fetch_target(target)

    async def refresh_available_phones(self) -> dict[str, int]:
        targets = self.repository.list_available_fetch_targets()
        completed = 0
        failed = 0

        async with self._refresh_lock:
            semaphore = asyncio.Semaphore(5)

            async def run_target(target: dict[str, Any]) -> None:
                nonlocal completed, failed
                async with semaphore:
                    outcome = await self._fetch_target(target)
                    if outcome["status"] == "ok":
                        completed += 1
                    else:
                        failed += 1

            await asyncio.gather(*(run_target(target) for target in targets))

        return {"completed": completed, "failed": failed}

    async def _fetch_target(self, target: dict[str, Any]) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.request_timeout_seconds, follow_redirects=True) as client:
                response = await client.get(target["code_url"])
                response.raise_for_status()
        except httpx.HTTPError as exc:
            self.repository.record_fetch_error(target["id"], f"提取失败：{exc.__class__.__name__}")
            return {"status": "error"}

        parsed_message = parse_verification_message(response.text)
        if parsed_message is None:
            self.repository.record_fetch_error(target["id"], "未找到验证码")
            return {"status": "no_code"}

        self.repository.record_verification_message(target["id"], parsed_message)
        return {"status": "ok", "code": parsed_message.code}
