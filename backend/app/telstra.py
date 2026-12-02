"""Client for the four Telstra IoT Fest APIs.

Request and response shapes follow the TDev OpenAPI specs (Network Availability v1.1,
IoT Loss of Connectivity v0.1) and CAMARA (Location Verification 3.0, Location
Retrieval 0.5). Every call is written to the API log the console shows.

mode = "mock": the simulator answers in the documented format.
mode = "live": the TDev sandbox answers; if a call fails, the mock answer is used and
               the log says so, so the demo never stalls.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
import uuid
from typing import Any, Callable
from urllib.parse import quote, urlencode

import httpx

from .config import MELBOURNE, Settings
from .sim import Simulator
from .store import Store

NA_CACHE_SECONDS = 45.0  # real seconds a live Network Availability answer is reused by the demo loop


class TelstraClient:
    def __init__(self, settings: Settings, store: Store, sim: Simulator | None = None) -> None:
        self.s = settings
        self.store = store
        self.sim = sim
        self._token: str | None = None
        self._token_expiry = 0.0
        self.responses: dict[str, dict] = {}
        self._http = httpx.AsyncClient(timeout=15.0)
        self._na_cache: dict[tuple[str, str, str], tuple[float, dict]] = {}
        self._last_summary: dict[str, str] = {}
        # While the demo jumps hours ahead (judge chapters, rehearsals), reuse live outage answers instead of
        # re-asking the sandbox hundreds of times: the scenario timeline is placed on the demo clock anyway.
        self.fast_forwarding = False

    async def outage_record(self, suburb: str, state: str, postcode: str) -> tuple[dict | None, str]:
        """The Network Availability record the demo is built on: (current item, 'live' | 'replay').

        Called before the simulator exists, so the offline answer comes straight from the
        recorded sandbox response.
        """
        from .replay import replay
        params = {"suburb": suburb, "state": state, "postcode": postcode}
        path = f"{self.s.na_path}?{urlencode(params, quote_via=quote, safe='')}"
        result = await self._call(
            "Network Availability", "GET", self.s.api_base.rstrip("/") + path, path,
            mock=lambda: replay.network_status(postcode),
            summarise=lambda r: (f"{suburb} {postcode}: current {len(r.get('current') or [])} "
                                 f"(the outage this demo is built on)"),
        )
        last = self.store.one("SELECT mode FROM api_log ORDER BY id DESC LIMIT 1") or {}
        source = "live" if last.get("mode") == "live" else "replay"
        items = [i for b in ("current", "near_future", "past") for i in (result.get(b) or [])]
        return (items[0] if items else None), source

    def _now_iso(self) -> str:
        clock_now = self.sim.clock.now() if self.sim else datetime.now(MELBOURNE)
        return clock_now.isoformat(timespec="seconds")

    @property
    def mode(self) -> str:
        return "live" if self.s.live else "mock"

    async def aclose(self) -> None:
        await self._http.aclose()

    # ------------------------------------------------------------- plumbing
    async def _token_value(self) -> str:
        if self.s.access_token:
            return self.s.access_token
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        data = {
            "grant_type": "client_credentials",
            "client_id": self.s.client_id,
            "client_secret": self.s.client_secret,
        }
        if self.s.scopes:
            data["scope"] = self.s.scopes
        r = await self._http.post(self.s.token_url, data=data)
        r.raise_for_status()
        body = r.json()
        self._token = body["access_token"]
        self._token_expiry = time.time() + int(body.get("expires_in", 3600))
        return self._token

    @staticmethod
    def _headers(correlation_id: str, token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Accept-Charset": "utf-8",
            "Content-Type": "application/json",
            "Content-Language": "en-au",
            "Correlation-Id": correlation_id,
        }

    async def _call(
        self,
        api: str,
        method: str,
        url: str,
        display_path: str,
        mock: Callable[[], dict],
        summarise: Callable[[dict], str],
        params: dict | None = None,
        body: dict | None = None,
        allow_partial: bool = False,
        dedupe: str | None = None,
    ) -> dict:
        correlation_id = str(uuid.uuid4())
        started = time.perf_counter()
        status, mode = 200, "mock"
        if self.s.live and url:
            try:
                token = await self._token_value()
                headers = self._headers(correlation_id, token)
                if api.startswith("Location "):
                    headers["x-correlator"] = headers.pop("Correlation-Id")
                r = await self._http.request(method, url, params=params, json=body,
                                             headers=headers)
                status = r.status_code
                result = r.json()
                if not isinstance(result, dict):
                    raise RuntimeError("API returned an unexpected response shape")
                self.responses[api] = result
                if status >= 300:
                    raise RuntimeError(f"HTTP {status}")
                body_status = result.get("status")
                if isinstance(body_status, int) and body_status >= 400:
                    raise RuntimeError("API returned an error status in its body")
                partial = (allow_partial and status == 207
                           and isinstance(result.get("subscriptions"), list))
                if result.get("errors") and not partial:
                    raise RuntimeError("API returned validation errors")
                mode = "live partial" if partial else "live"
            except Exception as exc:  # noqa: BLE001 - any failure falls back to the recorded answer
                result = mock()
                mode = f"live failed ({type(exc).__name__}) - recorded answer used"
                status = status if status >= 300 else 0
        else:
            result = mock()
            mode = "replay"  # a recorded real sandbox answer (fixtures/sandbox.json)
            if self.s.mode == "live":
                mode = "replay (missing credentials or sandbox URL)"
        summary = summarise(result)
        if dedupe and mode.startswith("replay"):
            # Offline polling repeats the same recorded answer; log it only when it changes.
            if self._last_summary.get(dedupe) == summary:
                return result
            self._last_summary[dedupe] = summary
        self.store.insert("api_log", {
            "sim_ts": self._now_iso(),
            "api": api, "method": method, "path": display_path,
            "status": status if not mode.startswith("replay") else (result.get("status") or 200),
            "ms": int((time.perf_counter() - started) * 1000),
            "correlation_id": correlation_id, "mode": mode, "summary": summary,
            "request": json.dumps(body or params or {}, separators=(",", ":"))[:2000],
            "response": json.dumps(result, separators=(",", ":"))[:6000],
        })
        return result

    def log_proposed(self, api: str, path: str, summary: str) -> None:
        """Record a call to an API we propose Telstra adds (simulated in the demo)."""
        self.store.insert("api_log", {
            "sim_ts": self._now_iso(),
            "api": api, "method": "POST", "path": path, "status": 202, "ms": 0,
            "correlation_id": str(uuid.uuid4()), "mode": "proposed API (simulated)", "summary": summary,
        })

    # ----------------------------------------------------------------- APIs
    async def network_status(self, suburb: str, state: str, postcode: str,
                             demo_timeline: bool = False, *, trace: bool = False) -> dict:
        params = {"suburb": suburb, "state": state, "postcode": postcode}
        query = urlencode(params, quote_via=quote, safe="")
        path = f"{self.s.na_path}?{query}"

        def summarise(r: dict) -> str:
            return (f"{suburb} {postcode}: current {len(r.get('current') or [])}, "
                    f"past {len(r.get('past') or [])}, near future {len(r.get('near_future') or [])}")

        key = (suburb.upper(), state.upper(), postcode)
        cached = self._na_cache.get(key)
        fresh_enough = cached and (self.fast_forwarding or time.monotonic() - cached[0] < NA_CACHE_SECONDS)
        if self.s.live and demo_timeline and fresh_enough and not trace:
            # The demo clock runs fast; don't hit the sandbox for every simulated poll.
            return self.sim.rebase_network_status(cached[1], suburb, state, postcode)
        result = await self._call(
            "Network Availability", "GET", self.s.api_base.rstrip("/") + path, path,
            mock=lambda: self.sim.network_status(suburb, state, postcode),
            summarise=summarise, dedupe=None if trace else f"NA {postcode}",
        )
        last = self.store.one("SELECT mode FROM api_log ORDER BY id DESC LIMIT 1") or {}
        if demo_timeline and last.get("mode") == "live":  # only the demo loop's polls use the cache
            self._na_cache[key] = (time.monotonic(), result)
        if (self.s.live and demo_timeline and self.sim and not getattr(self.sim, "operations", False)
                and postcode == self.sim.outage["postcode"]):
            # The sandbox's Footscray record is always "current": keep the record, but place it on
            # the demo clock (current during the outage, past after it).
            result = self.sim.rebase_network_status(result, suburb, state, postcode)
            row = self.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            if row and row["mode"] == "live":
                self.store.update("api_log", "id", row["id"], {
                    "mode": "live + simulated timeline",
                    "summary": summarise(result) + "; outage states and times are simulated",
                })
        return result

    async def loc_subscribe(self, msisdns: list[str], callback: str) -> dict:
        # Loss of Connectivity rejects E.164 "+" numbers (FIELD_INVALID msisdnFormat,
        # observed live 30 Nov 2026); it wants digits only, unlike the location APIs.
        msisdns = [m.strip().lstrip("+") for m in msisdns]
        body = {
            "monitoringType": "LOSS_OF_CONNECTIVITY",
            "subscriptions": [{"msisdn": msisdns, "notificationDestination": callback}],
        }

        def summarise(r: dict) -> str:
            ok = len(r.get("subscriptions") or [])
            bad = len(r.get("errors") or [])
            return f"subscribed {ok} alarm SIMs" + (f", {bad} errors" if bad else "")

        return await self._call(
            "Loss of Connectivity", "POST", self.s.api_base + self.s.loc_path, self.s.loc_path,
            mock=lambda: self.sim.loc_subscribe(msisdns, callback), summarise=summarise, body=body,
            allow_partial=True,
        )

    async def location_verify(self, msisdn: str, lat: float, lon: float, radius_m: float,
                              max_age: int = 600) -> dict:
        phone = "+" + msisdn.lstrip("+")
        body = {
            "device": {"phoneNumber": phone},
            "area": {"areaType": "CIRCLE", "center": {"latitude": lat, "longitude": lon},
                     "radius": int(radius_m)},
            "maxAge": max_age,
        }

        def summarise(r: dict) -> str:
            rate = f" ({r['matchRate']}%)" if r.get("matchRate") is not None else ""
            return f"{phone[:6]}… in {int(radius_m)} m circle: {r.get('verificationResult')}{rate}"

        return await self._call(
            "Location Verification", "POST",
            self.s.lv_url or self.s.api_base.rstrip("/") + "/location-verification/verify",
            "/location-verification/verify",
            mock=lambda: self.sim.location_verify(phone, lat, lon, radius_m),
            summarise=summarise, body=body,
        )

    async def location_retrieve(self, msisdn: str, max_age: int = 600) -> dict:
        phone = "+" + msisdn.lstrip("+")
        body = {"device": {"phoneNumber": phone}, "maxAge": max_age}

        def summarise(r: dict) -> str:
            area: dict[str, Any] = r.get("area") or {}
            if area.get("areaType") == "CIRCLE":
                return f"{phone[:6]}…: circle, radius {area.get('radius')} m"
            return f"{phone[:6]}…: {area.get('areaType', 'no area')}"

        return await self._call(
            "Location Retrieval", "POST",
            self.s.lr_url or self.s.api_base.rstrip("/") + "/location-retrieval/retrieve",
            "/location-retrieval/retrieve",
            mock=lambda: self.sim.location_retrieve(phone), summarise=summarise, body=body,
        )
