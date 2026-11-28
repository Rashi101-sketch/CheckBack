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
        client.s = replace(settings, mode="live", client_id="test-client", client_secret="test-secret")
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
