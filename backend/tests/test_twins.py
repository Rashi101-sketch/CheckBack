"""The live moment: real phones play Arthur's pendant and his daughter Sam."""
import time

from fastapi.testclient import TestClient

from app.main import app, world


def test_phones_drive_arthurs_recovery_with_operator_approval():
    with TestClient(app) as client:
        world.claims["pendant"].clear()
        world.claims["family"].clear()
        assert client.post("/api/twin/D102/claim", json={"role": "pendant"}).status_code == 200
        assert client.post("/api/twin/D102/claim", json={"role": "family"}).status_code == 200
        assert client.post("/api/sim/chapter", json={"id": "recovery"}).status_code == 200

        case = client.get("/api/state").json()["cases"]
        arthur = next(c for c in case if c["device_id"] == "D102")
        assert arthur["owner"] == "Operator: approve text"  # people approve every text
        detail = client.get(f"/api/cases/{arthur['id']}").json()
        assert [m["direction"] for m in detail["messages"]] == ["draft"]

        # The small status a hardware pendant polls.
        status = client.get("/api/twin/D102").json()
        assert status == {"online": False, "restarting": False, "manual": True, "case": "awaiting_test"} or             (status["online"] is False and status["manual"] is True)
        assert client.get("/api/twin/D999").status_code == 404

        # The pendant can't send anything while it's stuck.
        assert client.post("/api/twin/D102/test").json()["sent"] is False
        assert client.post(f"/api/cases/{arthur['id']}/approve-text").status_code == 200
        assert client.post(f"/api/cases/{arthur['id']}/approve-text").status_code == 409  # only once

        # Sam restarts it; the person at the pendant holds the power button (real seconds, not demo time).
        assert client.post("/api/twin/D102/family-reply", json={"reply": "DONE"}).status_code == 200
        assert client.post("/api/twin/D102/restart").status_code == 200
        deadline = time.time() + 10
        while not world.sim.truth["D102"]["online"] and time.time() < deadline:
            time.sleep(0.2)
        assert world.sim.truth["D102"]["online"]
        assert client.post("/api/twin/D102/test").json()["sent"] is True
        pending = client.get(f"/api/cases/{arthur['id']}").json()["case"]
        assert pending["family_test_pending"] == 1  # the test went to Sam, who must confirm it arrived

        assert client.post("/api/twin/D102/family-reply", json={"reply": "GOT IT"}).status_code == 200
        done = client.get(f"/api/cases/{arthur['id']}").json()
        assert done["case"]["status"] == "verified" and done["case"]["group"] == "protected"
        assert {"SMS to family", "Person"} <= {e["source"] for e in done["history"]}

        # Phone views carry what each phone needs.
        family = client.get("/api/config").json()
        assert family["phone_base"].startswith("http")
        world.claims["pendant"].clear()
        world.claims["family"].clear()
