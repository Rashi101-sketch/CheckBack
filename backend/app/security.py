"""HTTP guardrails for a single-process, synthetic-data demonstration.

These controls are not a substitute for provider IAM, carrier callback signatures,
tenant isolation or a production monitoring system.
"""
from __future__ import annotations

import secrets
import time
import uuid
from collections import OrderedDict, deque
from urllib.parse import urlsplit

from starlette.responses import JSONResponse

from .config import settings


class SecurityBoundary:
    def __init__(self, app, config=None):
        self.app = app
        self.config = config or settings
        self.requests = OrderedDict()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        s = self.config
        path, method = scope["path"], scope["method"]
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        request_id = str(uuid.uuid4())

        async def secure_send(message):
            if message["type"] == "http.response.start":
                script = "'self'"  # no inline scripts anywhere (the pitch deck is part of the app now)
                # Live updates use a WebSocket back to this same host only.
                host = headers.get(b"host", b"").decode("latin1")
                sockets = f" ws://{host} wss://{host}" if host and all(c.isalnum() or c in ".-:[]" for c in host) else ""
                csp = (f"default-src 'self'; script-src {script}; style-src 'self' 'unsafe-inline'; "
                       "img-src 'self' data: https://tile.openstreetmap.org https://*.tile.openstreetmap.org; "
                       f"connect-src 'self'{sockets}; "
                       "font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; "
                       "form-action 'self'")
                extras = {b"x-content-type-options": b"nosniff", b"x-frame-options": b"DENY",
                          b"referrer-policy": b"no-referrer", b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
                          b"content-security-policy": csp.encode(), b"x-request-id": request_id.encode()}
                if path.startswith(("/api/", "/webhooks/")):
                    extras[b"cache-control"] = b"no-store"
                if scope.get("scheme") == "https":
                    extras[b"strict-transport-security"] = b"max-age=31536000"
                message["headers"] = [(k, v) for k, v in message.get("headers", []) if k.lower() not in extras] + list(extras.items())
            await send(message)

        async def reject(status, detail):
            await JSONResponse({"detail": detail, "request_id": request_id}, status_code=status)(scope, receive, secure_send)

        ingestion = path.startswith("/webhooks/") or path in ("/api/device-signals", "/api/device-health")
        operator = path.startswith("/api/") and path not in ("/api/health", "/api/config") and not ingestion
        expected = s.ingest_token if ingestion else s.operator_token
        provided = headers.get(b"x-checkback-key", b"")
        if ingestion and s.public_demo:
            return await reject(403, "External signal ingestion is disabled in the public simulation")
        if (ingestion and (expected or s.environment == "deployment")) or (operator and not s.public_demo and expected):
            if not expected or not secrets.compare_digest(provided, expected.encode()):
                return await reject(401, "A valid CheckBack access key is required")
        if operator and s.environment == "deployment" and not s.public_demo and not expected:
            return await reject(503, "Operator access is not configured")

        if method not in ("GET", "HEAD", "OPTIONS"):
            origin = headers.get(b"origin", b"").decode("latin1")
            if origin and s.environment == "deployment":
                if urlsplit(origin).netloc.lower() != headers.get(b"host", b"").decode("latin1").lower():
                    return await reject(403, "Cross-origin changes are not allowed")
            try:
                size = int(headers.get(b"content-length", b"0"))
                if size < 0 or size > s.max_body_bytes:
                    return await reject(413, "Request body exceeds the allowed size")
            except ValueError:
                return await reject(400, "Invalid Content-Length")
            now = time.monotonic()
            identity = scope.get("client", ("unknown", 0))[0]
            history = self.requests.setdefault(identity, deque())
            self.requests.move_to_end(identity)
            while history and history[0] < now - 60:
                history.popleft()
            if len(history) >= s.mutation_limit:
                return await reject(429, "Too many changes; wait a minute before retrying")
            history.append(now)
            while len(self.requests) > 2048:
                self.requests.popitem(last=False)
            parts, total = [], 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                total += len(chunk)
                if total > s.max_body_bytes:
                    return await reject(413, "Request body exceeds the allowed size")
                parts.append(chunk)
                if not message.get("more_body", False):
                    break
            body = b"".join(parts)
            delivered = False

            async def bounded_receive():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return await receive()
            return await self.app(scope, bounded_receive, secure_send)
        return await self.app(scope, receive, secure_send)
