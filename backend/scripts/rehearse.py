"""Run two repeatable demo rehearsals with a private database and local fixtures."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def rehearse() -> dict:
    from app.main import World
    from app.sim import OUTAGE

    world = World(direct_webhook=True)
    runs = []
    try:
        for _ in range(2):
            if runs:
                await world.telstra.aclose()
            await world.build()
            until = OUTAGE["end"] + timedelta(minutes=90)
            while world.clock.now() < until:
                world.clock.jump_to(world.clock.now() + timedelta(seconds=30))
                await world.sim.run_due()
                await world.engine.tick()
                await asyncio.sleep(0)
            snapshot = world.engine.snapshot()
            metrics = snapshot["metrics"]
            cases = {case["device_id"]: case for case in snapshot["cases"]}
            assert metrics["potentially_affected"] == 26, metrics
            assert metrics["still_open"] == 1 and metrics["people_needed"] == 7, metrics
            assert cases["D101"]["status"] == "verified"
            assert "family" in cases["D102"]["fixed_by"]
            assert cases["D103"]["owner"] == "Field support - R. Patel"
            runs.append(metrics)
        assert runs[0] == runs[1], "Reset changed the deterministic scenario results"
        return {"mode": "mock", "runs": runs, "sandbox_verified": False,
                "recovery_actions": "simulated", "baseline": "call everyone in the affected area"}
    finally:
        await world.close()
        world.store.conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="checkback-rehearsal-") as temporary:
        os.environ["TELSTRA_MODE"] = "mock"
        os.environ["CHECKBACK_DB"] = str(Path(temporary) / "rehearsal.db")
        os.environ["PORT"] = "59999"
        result = asyncio.run(rehearse())
        # app.main also constructs the default World at import time.
        from app.main import world as default_world
        default_world.store.conn.close()
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
