"""Settings, read from environment variables (and an optional backend/.env file).

Telstra credentials and generated access tokens remain on the server.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Melbourne is on AEDT (UTC+11) from October to April, which covers the demo period.
# A fixed offset avoids needing a timezone database on Windows.
MELBOURNE = timezone(timedelta(hours=11), "AEDT")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # "mock" answers every Telstra call locally, in the exact documented format.
    # "live" calls the Telstra TDev sandbox and falls back to mock if a call fails.
    mode: str = os.getenv("TELSTRA_MODE", "mock").strip().lower()

    access_token: str = field(default=os.getenv("TELSTRA_ACCESS_TOKEN", "").strip(), repr=False)
    client_id: str = os.getenv("TELSTRA_CLIENT_ID", "")
    client_secret: str = os.getenv("TELSTRA_CLIENT_SECRET", "")
    token_url: str = os.getenv(
        "TELSTRA_TOKEN_URL",
        "https://prod.okapi.ogw.evolve.okapi.telstra.com/og-network-auth-prod"
        "/api/realms/network-auth/protocol/openid-connect/token",
    )
    scopes: str = os.getenv("TELSTRA_SCOPES", "")

    # Copy exact URLs from the sandbox's cURL commands if they differ.
    api_base: str = os.getenv(
        "TELSTRA_API_BASE",
        "https://prod.okapi.ogw.evolve.okapi.telstra.com/mobility/products-api",
    )
    na_path: str = os.getenv("NA_PATH", "/network-availability/v1/status")
    loc_path: str = os.getenv("LOC_PATH", "/loss-of-connectivity/v0/subscriptions")
    lv_url: str = os.getenv("LV_URL", "")
    lr_url: str = os.getenv("LR_URL", "")

    # Public HTTPS URL that Telstra posts loss events to (e.g. a Cloudflare quick tunnel).
    public_webhook_url: str = os.getenv("PUBLIC_WEBHOOK_URL", "")

    port: int = _int("PORT", 8000)
    db_path: str = os.getenv("CHECKBACK_DB", str(BASE_DIR / "checkback.db"))

    # How many network nudges per simulated minute (protects network signalling).
    nudge_rate_per_min: int = _int("NUDGE_RATE_PER_MIN", 4)

    @property
    def live(self) -> bool:
        return self.mode == "live" and bool(self.access_token or (self.client_id and self.client_secret))


settings = Settings()
