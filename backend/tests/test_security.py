import asyncio
from dataclasses import replace

import httpx
import pytest
from fastapi import FastAPI, Request

from app.config import settings
from app.security import SecurityBoundary

OPERATOR = "operator-test-" + "x" * 40
INGEST = "ingest-test-" + "y" * 40


def boundary(config):
    service = FastAPI()

    @service.api_route("/{path:path}", methods=["GET", "POST"])
    async def echo(path: str, request: Request):
        await request.body()
        return {"ok": True}
    return SecurityBoundary(service, config=config)


@pytest.mark.parametrize("path,key,status", [
    ("/api/state", "", 401),
    ("/api/state", OPERATOR, 200),
    ("/api/state", INGEST, 401),
    ("/api/health", "", 200),
    ("/api/config", "", 200),
    ("/api/device-signals", OPERATOR, 401),
    ("/api/device-signals", INGEST, 200),
    ("/api/device-health", OPERATOR, 401),
    ("/api/device-health", INGEST, 200),
    ("/api/device-health", "", 401),
    ("/webhooks/loss-of-connectivity", "", 401),
])
def test_operator_and_ingestion_access_are_separate(path, key, status):
    config = replace(settings, environment="deployment", public_demo=False,
                     operator_token=OPERATOR, ingest_token=INGEST)
    async def main():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=boundary(config)), base_url="https://test") as client:
            result = await client.post(path, json={}, headers={"X-CheckBack-Key": key})
            assert result.status_code == status
            assert result.headers["x-content-type-options"] == "nosniff"
            assert "frame-ancestors 'none'" in result.headers["content-security-policy"]
            assert "strict-transport-security" in result.headers
            assert OPERATOR not in result.text and INGEST not in result.text
    asyncio.run(main())


def test_public_demo_disables_ingestion_and_guards_requests():
    config = replace(settings, environment="deployment", public_demo=True, mode="mock", mutation_limit=3)
    async def main():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=boundary(config)), base_url="https://test") as client:
            assert (await client.post("/webhooks/loss-of-connectivity", json={})).status_code == 403
            assert (await client.post("/api/device-signals", json={})).status_code == 403
            assert (await client.post("/api/device-health", json={})).status_code == 403
            assert (await client.post("/api/sim/reset", json={}, headers={"Origin": "https://other.example"})).status_code == 403
            assert (await client.post("/api/sim/reset", content="x" * 65537)).status_code == 413
            async def chunks():
                yield b"x" * 33000
                yield b"x" * 33000
            assert (await client.post("/api/sim/reset", content=chunks())).status_code == 413
            for _ in range(2):
                assert (await client.post("/api/sim/reset", json={})).status_code == 200
            assert (await client.post("/api/sim/reset", json={})).status_code == 429
            assert (await client.get("/api/state")).status_code == 200
    asyncio.run(main())


def test_unsafe_deployment_configuration_fails_closed():
    with pytest.raises(RuntimeError, match="operator token"):
        replace(settings, environment="deployment", public_demo=False, operator_token="").validate_deployment()
    with pytest.raises(RuntimeError, match="TELSTRA_MODE=mock"):
        replace(settings, public_demo=True, mode="live").validate_deployment()
    with pytest.raises(RuntimeError, match="Ingestion tokens"):
        replace(settings, ingest_token="short").validate_deployment()
    assert not replace(settings, public_demo=True, mode="live", access_token="secret").live
    assert "secret" not in repr(replace(settings, access_token="secret", client_secret="secret"))
