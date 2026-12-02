"""Transport-independent reference adapter for a provider/firmware integration.

Sample locally; call prepare() when an existing uplink is available. Piggyback its result on a
provider message or POST to /api/device-health. Acknowledge only after the server accepts that
sequence. This is an integration reference, not installed firmware for commercial alarm models.
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime


def band(key: str, value):
    if key == "battery":
        return next((i for i, limit in enumerate((0, 5, 10, 20, 100)) if value <= limit), 4)
    if key == "rsrp_dbm":
        return 0 if value <= -115 else 1 if value <= -100 else 2
    if key == "modem_failures":
        return 0 if value == 0 else 1 if value < 3 else 2
    return value


class HealthReporter:
    def __init__(self, msisdn: str, interval_s: int = 900, seed: int | None = None) -> None:
        if not 60 <= interval_s <= 3600:
            raise ValueError("interval_s must be between 60 and 3600")
        self.msisdn, self.interval_s = msisdn, interval_s
        self.session = uuid.uuid4().hex
        self.rng = random.Random(seed)
        self.sample: dict = {}
        self.observed_at: dict = {}
        self.acknowledged: dict = {}
        self.pending: dict | None = None
        self.seq = 0
        self.next_heartbeat = 0.0
        self.retry_at = 0.0
        self.failures = 0
        self.last_emit = -float("inf")
        self.pending_full = False

    def observe(self, at: datetime, **metrics) -> None:
        # The caller supplies only measurements the hardware actually supports.
        if at.tzinfo is None:
            raise ValueError("Observation times need a timezone")
        self.sample.update({key: value for key, value in metrics.items() if value is not None})
        self.observed_at.update({key: at.isoformat() for key, value in metrics.items() if value is not None})

    def prepare(self, now: datetime) -> dict | None:
        if now.tzinfo is None:
            raise ValueError("A timezone-aware sample time is required")
        at = now.timestamp()
        if self.pending:
            return self.pending if at >= self.retry_at else None
        if not self.sample:
            return None
        full = not self.acknowledged or at >= self.next_heartbeat
        changed = {key: value for key, value in self.sample.items()
                   if key not in self.acknowledged or band(key, value) != band(key, self.acknowledged[key])}
        if not full and (not changed or at - self.last_emit < 10):
            return None
        self.seq += 1
        self.pending = {"msisdn": self.msisdn, "session": self.session, "seq": self.seq,
                        "ts": now.isoformat(), "interval_s": self.interval_s,
                        "metrics": dict(self.sample if full else changed)}
        times = {key: self.observed_at[key] for key in self.pending["metrics"] if self.observed_at[key] != now.isoformat()}
        if times:
            self.pending["observed_at"] = times
        self.last_emit = at
        self.pending_full = full
        self.retry_at = at
        return self.pending

    def acknowledge(self, seq: int, now: datetime) -> None:
        if not self.pending or self.pending["seq"] != seq:
            return
        sampled_at = datetime.fromisoformat(self.pending["ts"]).timestamp()
        self.acknowledged.update(self.pending["metrics"])
        self.pending = None
        self.failures = 0
        if self.pending_full:
            self.next_heartbeat = sampled_at + self.interval_s * self.rng.uniform(0.9, 1.1)

    def failed(self, now: datetime) -> None:
        if self.pending:
            self.failures = min(self.failures + 1, 10)
            self.retry_at = now.timestamp() + min(300, 2 ** self.failures) * self.rng.uniform(0.9, 1.1)

    def resync(self) -> None:
        """Use when the server asks for a fresh full report after a long buffered outage."""
        self.pending = None
        self.acknowledged.clear()
        self.next_heartbeat = self.retry_at = 0
        self.failures = 0
