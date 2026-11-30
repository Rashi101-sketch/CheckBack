from fastapi.testclient import TestClient

from app.main import app, world


def test_websocket_views_and_chapter_jumps():
    with TestClient(app) as client:
        with client.websocket_connect("/ws?view=console") as ws:
            snap = ws.receive_json()
            assert snap["scenario"]["postcode"] == "3011"
            assert [c["id"] for c in snap["chapters"]] == ["before", "outage", "ken", "restore", "recovery", "proof"]
            assert snap["ladder"][0]["id"] == "wait"

        with client.websocket_connect("/ws?view=pendant&id=D102") as ws:
            pendant = ws.receive_json()
            assert pendant["view"] == "pendant" and pendant["client"]["name"] == "Arthur"
            assert pendant["twin"]["online"] is True
            assert "contact_phone" not in pendant["client"]  # phones get only what they need

        # Forward to the proof point, then back to the outage: the world is rebuilt and replayed.
        assert client.post("/api/sim/chapter", json={"id": "proof"}).status_code == 200
        proof = client.get("/api/state").json()
        assert proof["metrics"]["people_needed"] == 6
        assert client.post("/api/sim/chapter", json={"id": "outage"}).status_code == 200
        outage = client.get("/api/state").json()
        assert outage["now"] < proof["now"]
        assert all(c["group"] in ("offline", "urgent", "protected") for c in outage["cases"])

        with client.websocket_connect("/ws?view=family&id=D102") as ws:
            family = ws.receive_json()
            assert family["view"] == "family" and len(family["steps"]) == 3

        assert client.post("/api/sim/chapter", json={"id": "nope"}).status_code == 422
        # The live snapshot carries call summaries only; one call's bodies come on demand.
        row = client.get("/api/state").json()["api_log"][0]  # the outage jump rebuilt the world
        assert "response" not in row
        full = client.get(f"/api/telstra/calls/{row['id']}").json()
        assert full["id"] == row["id"] and "response" in full
        assert client.get("/api/telstra/calls/999999").status_code == 404

        # Live check refuses politely when the server has no sandbox credentials (tests run offline).
        assert client.post("/api/telstra/live-check").status_code == 409


def test_websocket_rejects_unknown_views():
    with TestClient(app) as client:
        try:
            with client.websocket_connect("/ws?view=admin") as ws:
                ws.receive_json()
            raise AssertionError("socket should have been closed")
        except Exception as exc:  # noqa: BLE001 - starlette raises WebSocketDisconnect
            assert "1008" in repr(exc) or "Disconnect" in type(exc).__name__
    assert world is not None
