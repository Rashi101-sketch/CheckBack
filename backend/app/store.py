"""SQLite storage. One file, no setup.

Client names, addresses and risk flags stay here. Telstra only ever receives
MSISDNs, a suburb and postcode, or a circle to check a device against.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    name TEXT, age INTEGER,
    suburb TEXT, state TEXT, postcode TEXT,
    lat REAL, lon REAL,
    lives_alone INTEGER, risk TEXT,
    monitoring TEXT,              -- 'centre' (monitoring centre) or 'family'
    contact_name TEXT, contact_phone TEXT,
    spotlight TEXT, story TEXT      -- demo story people (synthetic)
);
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY,
    client_id TEXT, msisdn TEXT, sandbox_msisdn TEXT,
    model TEXT, kind TEXT,        -- kind: 'home_unit' or 'mobile_pendant'
    carrier TEXT,                 -- 'Telstra' or 'Optus'
    backup_route TEXT,            -- 'none', 'ethernet', 'wifi', 'unknown'
    backup_status TEXT,           -- 'not_recorded', 'configured', 'verified', 'unknown'
    battery_hours REAL,
    connected INTEGER DEFAULT 1,
    last_seen TEXT,
    last_test_at TEXT, last_test_seq INTEGER DEFAULT 0,
    backup_test_at TEXT, backup_test_seq INTEGER DEFAULT 0,
    iccid TEXT, imei TEXT         -- optional: Control Center session lookups, and spotting a moved SIM
);
CREATE TABLE IF NOT EXISTS outages (
    id TEXT PRIMARY KEY,
    suburb TEXT, state TEXT, postcode TEXT,
    start_ts TEXT, end_ts TEXT,
    root_cause TEXT, description TEXT, is_planned INTEGER, technology TEXT,
    affected_area TEXT,
    state_now TEXT,               -- 'upcoming', 'current', 'ended'
    recovery_started_at TEXT,
    lv_circle TEXT
);
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT, outage_id TEXT,
    status TEXT, rung TEXT, rung_started_at TEXT,
    opened_at TEXT, recovery_from TEXT,
    reconnected_at TEXT, verified_at TEXT, closed_at TEXT,
    explained INTEGER, reason_code INTEGER,
    owner TEXT, next_action TEXT,
    priority REAL DEFAULT 0, priority_why TEXT,
    location_check TEXT, search_area TEXT,
    fixed_by TEXT, family_test_pending INTEGER DEFAULT 0,
    seq_at_open INTEGER DEFAULT 0,
    people_needed INTEGER DEFAULT 0,
    family_test_route TEXT,
    diagnosis TEXT,               -- the latest verdict (app/triage.py) with its evidence, as JSON
    tried TEXT                    -- the steps already taken for this case, as JSON
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT, kind TEXT, device_id TEXT, case_id INTEGER, text TEXT, actor TEXT,
    source TEXT                   -- which API, feed or person the line came from
);
CREATE TABLE IF NOT EXISTS api_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sim_ts TEXT, api TEXT, method TEXT, path TEXT, status INTEGER, ms INTEGER,
    correlation_id TEXT, mode TEXT, summary TEXT,
    request TEXT, response TEXT     -- bodies shown in the API inspector (no credentials)
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT, direction TEXT, channel TEXT, party TEXT, device_id TEXT, case_id INTEGER, body TEXT
);
CREATE TABLE IF NOT EXISTS device_health (
    device_id TEXT PRIMARY KEY,
    session TEXT, seq INTEGER, sampled_at TEXT, received_at TEXT,
    interval_s INTEGER, fields TEXT, previous_battery TEXT, last_healthy_at TEXT,
    source TEXT
);
CREATE TABLE IF NOT EXISTS health_losses (
    device_id TEXT PRIMARY KEY,
    lost_at TEXT, received_at TEXT, reason TEXT, snapshot TEXT, network TEXT
);
CREATE INDEX IF NOT EXISTS health_losses_time ON health_losses(lost_at);
CREATE TABLE IF NOT EXISTS health_network (
    postcode TEXT PRIMARY KEY, status TEXT, checked_at TEXT, source TEXT
);
"""

TABLES = ["clients", "devices", "outages", "cases", "events", "api_log", "messages",
          "device_health", "health_losses", "health_network"]


class Store:
    def __init__(self, path: str) -> None:
        self._lock = threading.RLock()
        self.version = 0
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        # WAL + NORMAL sync: fast enough for many small writes, still safe on a crash.
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(SCHEMA)
        # Keep existing demo databases usable when upgrading the verification rule.
        for table, columns in {
            "devices": {"backup_test_at": "TEXT", "backup_test_seq": "INTEGER DEFAULT 0",
                        "iccid": "TEXT", "imei": "TEXT"},
            "cases": {"family_test_route": "TEXT", "diagnosis": "TEXT", "tried": "TEXT"},
            "clients": {"spotlight": "TEXT", "story": "TEXT"},
            "api_log": {"request": "TEXT", "response": "TEXT"},
            "events": {"source": "TEXT"},
        }.items():
            existing = {row["name"] for row in self.conn.execute(f"PRAGMA table_info({table})")}
            for name, definition in columns.items():
                if name not in existing:
                    self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
        self.conn.commit()

    def reset(self) -> None:
        with self._lock:
            for t in TABLES:
                self.conn.execute(f"DROP TABLE IF EXISTS {t}")
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def q(self, sql: str, args: tuple | list = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql: str, args: tuple | list = ()) -> dict[str, Any] | None:
        with self._lock:
            row = self.conn.execute(sql, args).fetchone()
            return dict(row) if row else None

    def x(self, sql: str, args: tuple | list = ()) -> int:
        with self._lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            self.version += 1  # lets the live-update hub push only when something changed
            return cur.lastrowid or 0

    def insert(self, table: str, row: dict[str, Any]) -> int:
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        return self.x(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(row.values()))

    def update(self, table: str, key: str, key_value: Any, changes: dict[str, Any]) -> None:
        if not changes:
            return
        sets = ", ".join(f"{k} = ?" for k in changes)
        self.x(f"UPDATE {table} SET {sets} WHERE {key} = ?", [*changes.values(), key_value])


def dumps(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"))
