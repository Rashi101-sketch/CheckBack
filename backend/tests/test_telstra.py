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
