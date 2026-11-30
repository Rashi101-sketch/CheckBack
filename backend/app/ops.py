"""Operations mode: CheckBack runs a provider's real fleet on real signals, with nothing simulated.

In the demo, the Simulator plays the alarms and the people. Here this class stands in its place and
does nothing on its own: CheckBack's decisions wait for real inputs instead.
- Outages: Telstra Network Availability, polled for every postcode in the fleet.
- Alarms dropping off: Telstra IoT Loss of Connectivity callbacks to /webhooks/loss-of-connectivity.
- Alarms proving they work: the provider's monitoring platform posts test signals to /api/device-signals.
- People: family texts always wait for an operator to approve them; replies come back through the
  family page (/family/<device_id>) or the case screen.
When Telstra mode is "mock" (offline), Telstra's answers are the recorded sandbox responses, as they are.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from .replay import replay
from .sim import SimClock


class _Everyone(set):
    """Every alarm has a real person behind it, so nothing is ever 'played' automatically."""

    def __contains__(self, item: object) -> bool:  # noqa: D105
        return True


class LiveField:
    operations = True
    autopilot = False

    def __init__(self, clock: SimClock, area: dict) -> None:
        self.clock = clock
        self.engine: Any = None
        self.manual = _Everyone()
        self.family_manual = _Everyone()
        self.truth: dict[str, dict] = {}
        # Shown where the demo shows its scripted outage: here, just the fleet's main area.
        self.outage = {"start": None, "end": None, "suburb": area["suburb"], "postcode": area["postcode"],
                       "technology": None, "is_planned": None, "root_cause": None, "source": "operations"}

    # ------------------------------------------------ no scripted events
    async def run_due(self) -> None:
        return None

    def next_event_time(self) -> datetime | None:
        return None

    # ------------------------------------------------ the engine's actions: real systems carry them out
    def on_unexplained(self, case: dict) -> None:
        pass

    def on_family_test(self, case: dict) -> None:
        pass

    def network_nudge(self, dev_id: str) -> None:
        pass

    def device_command(self, dev_id: str) -> None:
        pass

    def on_guidance(self, case: dict, channel: str) -> None:
        pass

    def physical_restart(self, dev_id: str) -> None:
        pass

    def twin_state(self, dev_id: str) -> dict:
        dev = self.engine.device(dev_id) if self.engine else {}
        return {"online": bool(dev.get("connected")), "battery": None, "test_seq": dev.get("last_test_seq"),
                "manual": True, "restarting": False}

    # ------------------------------------------------ Telstra answers when offline: recorded, unchanged
    def network_status(self, suburb: str, state: str, postcode: str) -> dict:
        return replay.network_status(postcode)

    def rebase_network_status(self, live: dict, suburb: str, state: str, postcode: str) -> dict:
        return live

    def loc_subscribe(self, msisdns: list[str], callback: str) -> dict:
        return replay.loc_subscribe(msisdns, callback)

    def location_verify(self, phone: str, lat: float, lon: float, radius: float) -> dict:
        return replay.location_verify(phone, self.clock.now().isoformat(timespec="seconds"))

    def location_retrieve(self, phone: str) -> dict:
        return replay.location_retrieve(phone, self.clock.now().isoformat(timespec="seconds"))
