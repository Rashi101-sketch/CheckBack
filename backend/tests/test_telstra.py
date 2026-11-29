import asyncio
from dataclasses import replace

import httpx
import pytest

from app.config import settings
from app.main import World


@pytest.mark.parametrize("status, expected_mode", [
    (200, "live"), (503, "live failed (RuntimeError) - mock used"),
])
def test_sandbox_log_distinguishes_live_responses_from_fallback(status, expected_mode):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        client = world.telstra
        client.s = replace(settings, mode="live", access_token="", client_id="test-client", client_secret="test-secret")
        await client._http.aclose()

        def respond(request):
            if request.url == httpx.URL(client.s.token_url):
                return httpx.Response(200, json={"access_token": "test-token"})
            assert request.headers["Authorization"] == "Bearer test-token"
            return httpx.Response(status, json={"current": [], "past": []})

        client._http = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        try:
            await client.network_status("MELBOURNE", "VIC", "3000")
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            assert row["mode"] == expected_mode
            assert "test-secret" not in str(row) and "test-token" not in str(row)
        finally:
            await world.close()

    asyncio.run(main())


@pytest.mark.parametrize("validation_error", [False, True])
def test_sandbox_encoding_and_raw_response(validation_error):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        client = world.telstra
        client.s = replace(settings, mode="live", access_token="sandbox-test-token",
                           client_id="", client_secret="")
        await client._http.aclose()
        response = {"status": 200, "current": [], "past": [{
            "suburb": "Box Hill", "state": "VIC", "postcode": "3128",
            "start_timestamp": "2026-11-29 18:22:42 Australia/Melbourne",
            "end_timestamp": "2026-11-29 22:49:40 Australia/Melbourne",
            "is_planned": True, "technology": "4G",
        }], "near_future": [], "far_future": []}
        if validation_error:
            response = {"errors": [{"code": "INVALID_ARGUMENT", "issue": "Invalid query"}]}

        def respond(request):
            assert request.url.params["suburb"] == "Box Hill"
            assert request.url.params["state"] == "VIC"
            assert b"suburb=Box%20Hill" in request.url.query
            return httpx.Response(200, json=response)

        client._http = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        try:
            result = await client.network_status("Box Hill", "VIC", "3128", demo_timeline=False)
            assert client.responses["Network Availability"] == response
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            if validation_error:
                assert row["mode"].startswith("live failed")
            else:
                assert row["mode"] == "live"
                assert result == response
                assert "affected_area" not in result["past"][0]
        finally:
            await world.close()

    asyncio.run(main())


@pytest.mark.parametrize("status", [200, 401])
def test_generated_token_is_used_without_an_oauth_request(status):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        client = world.telstra
        client.s = replace(settings, mode="live", access_token="sandbox-test-token",
                           client_id="", client_secret="")
        await client._http.aclose()
        requests = []

        def respond(request):
            requests.append(request)
            assert request.method == "GET"
            assert request.headers["Authorization"] == "Bearer sandbox-test-token"
            return httpx.Response(status, json={"current": [], "past": []})

        client._http = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        try:
            assert client.mode == "live"
            assert "sandbox-test-token" not in repr(client.s)
            await client.network_status("MELBOURNE", "VIC", "3000")
            assert len(requests) == 1
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            assert row["mode"] == ("live" if status == 200 else "live failed (RuntimeError) - mock used")
            assert row["status"] == status
            assert "sandbox-test-token" not in str(row)
        finally:
            await world.close()

    asyncio.run(main())
