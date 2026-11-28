import sqlite3

from app.store import Store


def test_legacy_database_retains_records_and_gains_backup_evidence(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE devices (
                id TEXT PRIMARY KEY, backup_status TEXT,
                last_test_at TEXT, last_test_seq INTEGER DEFAULT 0
            );
            CREATE TABLE cases (
                id INTEGER PRIMARY KEY, status TEXT,
                family_test_pending INTEGER DEFAULT 0
            );
            INSERT INTO devices (id, backup_status, last_test_seq)
                VALUES ('legacy-alarm', 'verified', 7);
            INSERT INTO cases (id, status) VALUES (1, 'awaiting_test');
        """)
    store = Store(str(path))
    try:
        device = store.one("SELECT * FROM devices WHERE id = ?", ("legacy-alarm",))
        assert device["last_test_seq"] == 7
        assert device["backup_test_at"] is None
        assert device["backup_test_seq"] == 0
        assert store.one("SELECT * FROM cases WHERE id = 1")["family_test_route"] is None
    finally:
        store.conn.close()
