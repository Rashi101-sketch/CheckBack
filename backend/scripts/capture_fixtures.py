"""Record real Telstra sandbox answers as offline fixtures.

Run from backend/ with the sandbox API key in .env:
    .venv\\Scripts\\python.exe scripts\\capture_fixtures.py

Writes app/fixtures/sandbox.json. The offline (mock) mode replays these answers, so the
demo behaves the same with or without internet. No tokens or secrets are written.
"""
from __future__ import annotations

import asyncio
import json
import os
import uuid
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

os.environ["TELSTRA_MODE"] = "live"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from app.config import settings  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "app" / "fixtures" / "sandbox.json"

NA_TUPLES = [
    ("Footscray", "VIC", "3011"),       # sample: current outage
    ("Scarborough", "WA", "6019"),      # sample: past outage
    ("Prospect", "SA", "5082"),         # sample: planned outage
    ("Parramatta", "NSW", "2150"),      # sample: no records
    ("Melbourne", "VIC", "3000"),       # where Ken's pendant is found: no records
    ("West Footscray", "VIC", "3012"),  # neighbouring suburb: no records
]
# Location test numbers documented by the sandbox; any other number answers TRUE / circle.
LV_NUMBERS = {"+61412345678": "default", "+61400002001": "false", "+61400002002": "partial"}
FOOTSCRAY = {"latitude": -37.8008, "longitude": 144.8990}


async def main() -> None:
    async with httpx.AsyncClient(timeout=20) as http:
        token = settings.access_token
        if not token:
            r = await http.post(settings.token_url, data={
                "grant_type": "client_credentials", "client_id": settings.client_id,
                "client_secret": settings.client_secret})
            r.raise_for_status()
            token = r.json()["access_token"]
        base = settings.api_base.rstrip("/")

        def headers(corr: str, location: bool = False) -> dict:
            # Network Availability rejects requests without Content-Language and Accept-Charset.
            h = {"Authorization": f"Bearer {token}", "Accept": "application/json",
                 "Accept-Charset": "utf-8", "Content-Type": "application/json", "Content-Language": "en-au"}
            h["x-correlator" if location else "Correlation-Id"] = corr
            return h

        out: dict = {"captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "source": "Telstra TDev sandbox, called from the CheckBack backend",
                     "network_availability": {}, "location_verification": {}, "location_retrieval": {},
                     "loss_of_connectivity": {}}
        for suburb, state, postcode in NA_TUPLES:
            # Spaces must be %20, not "+" (the sandbox rejects "West+Footscray").
            query = urlencode({"suburb": suburb, "state": state, "postcode": postcode}, quote_via=quote)
            r = await http.get(f"{base}{settings.na_path}?{query}", headers=headers(str(uuid.uuid4())))
            r.raise_for_status()
            out["network_availability"][postcode] = r.json()
        for number, label in LV_NUMBERS.items():
            r = await http.post(base + "/location-verification/verify", headers=headers(str(uuid.uuid4()), True),
                                json={"device": {"phoneNumber": number},
                                      "area": {"areaType": "CIRCLE", "center": FOOTSCRAY, "radius": 2000},
                                      "maxAge": 600})
            r.raise_for_status()
            out["location_verification"][label] = r.json()
            r = await http.post(base + "/location-retrieval/retrieve", headers=headers(str(uuid.uuid4()), True),
                                json={"device": {"phoneNumber": number}, "maxAge": 600})
            r.raise_for_status()
            out["location_retrieval"][label] = r.json()
        r = await http.post(base + settings.loc_path, headers=headers(str(uuid.uuid4())),
                            json={"monitoringType": "LOSS_OF_CONNECTIVITY",
                                  "subscriptions": [{"msisdn": ["61412345678"],
                                                     "notificationDestination": "https://example.com/notifications"}]})
        r.raise_for_status()
        out["loss_of_connectivity"]["subscribe"] = r.json()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(OUT.parents[2])}")
    for pc, body in out["network_availability"].items():
        print(f"  NA {pc}: " + ", ".join(f"{k} {len(body.get(k) or [])}" for k in
                                         ("current", "past", "near_future", "far_future")))
    for label, body in out["location_verification"].items():
        print(f"  LV {label}: {body.get('verificationResult')}  LR: {out['location_retrieval'][label]['area']['areaType']}")


if __name__ == "__main__":
    asyncio.run(main())
