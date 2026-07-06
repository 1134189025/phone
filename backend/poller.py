from __future__ import annotations

import asyncio
import contextlib

from .fetcher import VerificationFetcher


class VerificationPoller:
    def __init__(self, fetcher: VerificationFetcher, interval_seconds: float):
        self.fetcher = fetcher
        self.interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task

    async def _run(self) -> None:
        while True:
            await self.fetcher.refresh_available_phones()
            await asyncio.sleep(self.interval_seconds)
