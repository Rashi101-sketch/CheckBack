"""Verify actual sandbox responses without treating mock fallbacks as success."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.replay import replay
from app.scenario import build_fleet, demo_start, outage_from_record
from app.config import settings
from app.sim import SimClock, Simulator
from app.store import Store
from app.telstra import TelstraClient


async def check(args: argparse.Namespace) -> int:
    missing = []
    if settings.mode != "live":
        missing.append("TELSTRA_MODE=live")
    if not settings.access_token and not settings.client_id:
        missing.append("TELSTRA_CLIENT_ID")
    if not settings.access_token and not settings.client_secret:
        missing.append("TELSTRA_CLIENT_SECRET")
    if args.api in ("all", "location"):
        if not args.msisdn:
            missing.append("--msisdn (an authorised sandbox number)")
    if args.api == "all":
        if not args.callback or not args.callback.startswith("https://"):
            missing.append("--callback (your public HTTPS webhook URL)")
    if missing:
        print(json.dumps({"verified": False, "missing": missing}, indent=2))
        return 2

    _, devices, truth = build_fleet()
    outage = outage_from_record(replay.network_status("3011")["current"][0], "replay")
    store = Store(":memory:")
    simulator = Simulator(SimClock(demo_start(outage)), truth, devices, outage)
    client = TelstraClient(settings, store, simulator)
    try:
        if args.api in ("all", "network"):
            await client.network_status(args.suburb, args.state, args.postcode, demo_timeline=False)
        if args.api == "all":
            await client.loc_subscribe([args.msisdn], args.callback)
        if args.api in ("all", "location"):
            await client.location_verify(args.msisdn, -37.815, 144.965, 1500)
            await client.location_retrieve(args.msisdn)
        rows = store.q("SELECT api, status, mode, correlation_id, summary FROM api_log ORDER BY id")
        success = all(row["mode"] == "live" and 200 <= row["status"] < 300 for row in rows)
        success = success and not any("errors" in row["summary"] for row in rows)
        report = {"verified": success, "calls": rows,
                  "network_response": client.responses.get("Network Availability"),
                  "responses": client.responses,
                  "callback_verified": False,
                  "callback_note": "Confirm a Telstra-originated callback separately in the running app."}
        output = json.dumps(report, indent=2)
        if any(row["status"] == 401 for row in rows):
            report["authentication_hint"] = (
                "Gateway authentication rejected. Check the selected portal account, API key, "
                "API/environment permissions and complete current token. International participants "
                "should check the official hackathon-account invitation instructions. "
                "Compare with the same portal-generated request run locally."
            )
            output = json.dumps(report, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output + "\n", encoding="utf-8")
        print(output)
        return 0 if success else 1
    finally:
        await client.aclose()
        store.conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", choices=("network", "location", "all"), default="network")
    parser.add_argument("--suburb", default="Footscray")
    parser.add_argument("--state", default="VIC")
    parser.add_argument("--postcode", default="3011")
    parser.add_argument("--msisdn")
    parser.add_argument("--callback")
    parser.add_argument("--output", type=Path)
    raise SystemExit(asyncio.run(check(parser.parse_args())))
