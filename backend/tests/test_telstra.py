import asyncio
from dataclasses import replace

import httpx
import pytest

from app.config import settings
from app.main import World


@pytest.mark.parametrize("api,status,response,expected_mode", [
    ("verify", 200, {"verificationResult": "PARTIAL", "matchRate": 74}, "live"),
    ("retrieve", 200, {"area": {"areaType": "POLYGON", "boundary": []}}, "live"),
    ("verify", 200, {"status": 422, "code": "LOCATION_VERIFICATION.UNABLE_TO_LOCATE"},
     "live failed (RuntimeError) - recorded answer used"),
    ("subscribe", 207, {"status": 207, "subscriptions": [{"msisdn": "61412345678"}],
                        "errors": [{"status": 403, "msisdn": "61400000403"}]}, "live partial"),
    ("subscribe", 207, {"status": 207, "subscriptions": [],
                        "errors": [{"status": 409, "msisdn": "61400000409"}]}, "live partial"),
])
def test_observed_portal_contracts(api, status, response, expected_mode):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        client = world.telstra
        client.s = replace(settings, mode="live", access_token="test-token", lv_url="", lr_url="")
        await client._http.aclose()

        def respond(request):
            if api in ("verify", "retrieve"):
                assert request.headers["x-correlator"]
                assert "Correlation-Id" not in request.headers
                suffix = "/location-verification/verify" if api == "verify" else "/location-retrieval/retrieve"
                assert str(request.url) == client.s.api_base + suffix
            return httpx.Response(status, json=response)

        client._http = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        try:
            if api == "verify":
                result = await client.location_verify("61412345678", -37.8136, 144.9631, 2000)
            elif api == "retrieve":
                result = await client.location_retrieve("61412345678")
            else:
                result = await client.loc_subscribe(["61412345678"], "https://example.com/notifications")
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            assert row["mode"] == expected_mode
            assert "test-token" not in str(row)
            if expected_mode in ("live", "live partial"):
                assert result == response
        finally:
            await world.close()
    asyncio.run(main())


def test_html_response_is_a_failure_and_demo_mapping_is_explicit():
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        client = world.telstra
        client.s = replace(settings, mode="live", access_token="test-token")
        await client._http.aclose()
        response = {"status": 200, "current": [], "past": [], "near_future": [], "far_future": []}
        client._http = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=response)))
        try:
            assert await client.network_status("Footscray", "VIC", "3011") == response
            await client.network_status("Footscray", "VIC", "3011", demo_timeline=True)
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            assert row["mode"] == "live + simulated timeline"
            assert client.responses["Network Availability"] == response
            await client._http.aclose()
            client._http = httpx.AsyncClient(transport=httpx.MockTransport(
                lambda request: httpx.Response(200, text="<!doctype html><title>Telstra Dev</title>")))
            await client.location_retrieve("61412345678")
            row = world.store.one("SELECT * FROM api_log ORDER BY id DESC LIMIT 1")
            assert row["mode"].startswith("live failed")
        finally:
            await world.close()
    asyncio.run(main())


@pytest.mark.parametrize("status, expected_mode", [
    (200, "live"), (503, "live failed (RuntimeError) - recorded answer used"),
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
            assert row["mode"] == ("live" if status == 200 else "live failed (RuntimeError) - recorded answer used")
            assert row["status"] == status
            assert "sandbox-test-token" not in str(row)
        finally:
            await world.close()

    asyncio.run(main())
