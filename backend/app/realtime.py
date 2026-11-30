"""Live updates over WebSocket.

Each screen subscribes to the view it needs:
  /ws?view=console              the whole snapshot (operator console, judge mode, report)
  /ws?view=pendant&id=D102      one device (a phone acting as the pendant)
  /ws?view=family&id=D102       one client's case and messages (a phone acting as the family)

The hub pushes only when the store changed, or (while the demo clock runs) at most 4 times
a second so the clock moves smoothly. Screens fall back to polling /api/state if the socket drops.
"""
from __future__ import annotations

import asyncio
import contextlib
import time
from typing import Any, Callable

from fastapi import WebSocket

PUSH_INTERVAL = 0.5  # at most two pushes a second: smooth enough, and light on venue Wi-Fi


class Hub:
    def __init__(self) -> None:
        self.clients: dict[WebSocket, dict[str, str]] = {}
        self._last_version = -1
        self._last_push = 0.0

    async def connect(self, ws: WebSocket, view: str, ident: str) -> None:
        await ws.accept()
        self.clients[ws] = {"view": view, "id": ident}

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.pop(ws, None)

    async def send_one(self, ws: WebSocket, build: Callable[[str, str], Any]) -> None:
        sub = self.clients.get(ws)
        if sub is None:
            return
        with contextlib.suppress(Exception):
            await ws.send_json(build(sub["view"], sub["id"]))

    async def maybe_push(self, version: int, running: bool, build: Callable[[str, str], Any]) -> None:
        if not self.clients:
            return
        now = time.monotonic()
        changed = version != self._last_version
        if not changed and not (running and now - self._last_push >= 1.0):
            return
        if now - self._last_push < PUSH_INTERVAL:
            return  # changes since the last push go out in the next one
        self._last_version, self._last_push = version, now
        cache: dict[tuple[str, str], Any] = {}
        dead: list[WebSocket] = []
        for ws, sub in list(self.clients.items()):
            key = (sub["view"], sub["id"])
            if key not in cache:
                cache[key] = build(*key)
            try:
                await asyncio.wait_for(ws.send_json(cache[key]), timeout=2.0)
            except Exception:  # noqa: BLE001 - a closed or slow socket is dropped
                dead.append(ws)
        for ws in dead:
            # Close it, don't just forget it: otherwise the browser believes it's still connected,
            # never reconnects or falls back to polling, and its screen freezes.
            self.disconnect(ws)
            with contextlib.suppress(Exception):
                await asyncio.wait_for(ws.close(code=1011), timeout=1.0)


hub = Hub()
