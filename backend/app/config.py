"""Settings, read from environment variables (and an optional backend/.env file).

Telstra credentials and generated access tokens remain on the server.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent

MELBOURNE = ZoneInfo("Australia/Melbourne")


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
    client_secret: str = field(default=os.getenv("TELSTRA_CLIENT_SECRET", ""), repr=False)
    token_url: str = os.getenv(
        "TELSTRA_TOKEN_URL",
        # Sandbox token endpoint: form body with client_id + client_secret
        # (verified live 30 Nov 2026; the network-auth realm URL rejects TDev keys).
        "https://prod.okapi.ogw.evolve.okapi.telstra.com/telstradev/v1/sandbox/oauth/token",
    )
    scopes: str = os.getenv("TELSTRA_SCOPES", "")

    # Copy exact URLs from the sandbox's cURL commands if they differ.
    api_base: str = os.getenv(
        "TELSTRA_API_BASE",
        "https://prod.okapi.ogw.evolve.okapi.telstra.com/telstradev/v1/sandbox",
    )
    na_path: str = os.getenv("NA_PATH", "/network-availability/v1/status")
    loc_path: str = os.getenv("LOC_PATH", "/loss-of-connectivity/v0/subscriptions")
    lv_url: str = os.getenv("LV_URL", "")
    lr_url: str = os.getenv("LR_URL", "")

    # Evidence for the diagnosis. Both are optional: without them the demo's network twin answers in the
    # same documented format, and operations mode decides from the signals it does have.
    # Telstra IoT Connectivity Service API v2 (production; needs an ICM account and its own key).
    icm_base: str = os.getenv(
        "ICM_BASE", "https://prod.okapi.ogw.evolve.okapi.telstra.com/ogw-service-api-blue-v1/serviceapiblue/service-api")
    icm_token_url: str = os.getenv("ICM_TOKEN_URL", "https://tapi.telstra.com/v2/oauth/token")
    icm_client_id: str = os.getenv("ICM_CLIENT_ID", "")
    icm_client_secret: str = field(default=os.getenv("ICM_CLIENT_SECRET", ""), repr=False)
    # Cisco IoT Control Center REST (session details) and legacy SOAP (Send Cancel Location).
    cc_base: str = os.getenv("CC_BASE_URL", "").rstrip("/")
    cc_username: str = os.getenv("CC_USERNAME", "")
    cc_api_key: str = field(default=os.getenv("CC_API_KEY", ""), repr=False)
    cc_license_key: str = field(default=os.getenv("CC_LICENSE_KEY", ""), repr=False)
    cc_password: str = field(default=os.getenv("CC_PASSWORD", ""), repr=False)

    # Operations mode: the provider's own fleet (CSV, see app/fleet.py). Empty = the demo story.
    fleet_csv: str = os.getenv("CHECKBACK_FLEET", "").strip()

    # Public HTTPS URL that Telstra posts loss events to (e.g. a Cloudflare quick tunnel).
    public_webhook_url: str = os.getenv("PUBLIC_WEBHOOK_URL", "")

    port: int = _int("PORT", 8000)
    # The demo database is disposable: keep it in the system temp folder, never in the project folder.
    db_path: str = os.getenv("CHECKBACK_DB", str(Path(tempfile.gettempdir()) / "checkback-demo.db"))

    # How many network nudges per simulated minute (protects network signalling).
    nudge_rate_per_min: int = _int("NUDGE_RATE_PER_MIN", 4)

    environment: str = os.getenv("CHECKBACK_ENV", "development").strip().lower()
    public_demo: bool = os.getenv("CHECKBACK_PUBLIC_DEMO", "0") == "1"
    operator_token: str = field(default=os.getenv("CHECKBACK_OPERATOR_TOKEN", ""), repr=False)
    ingest_token: str = field(default=os.getenv("CHECKBACK_INGEST_TOKEN", ""), repr=False)
    # Render (and similar hosts) tell the app its own public hostname; trust exactly that one name.
    allowed_hosts: str = ",".join(h for h in (
        os.getenv("CHECKBACK_ALLOWED_HOSTS", "localhost,127.0.0.1,test,testserver"),
        os.getenv("RENDER_EXTERNAL_HOSTNAME", "")) if h)
    public_url: str = (os.getenv("CHECKBACK_PUBLIC_URL", "") or (
        f"https://{os.getenv('RENDER_EXTERNAL_HOSTNAME')}" if os.getenv("RENDER_EXTERNAL_HOSTNAME") else "")).rstrip("/")
    max_body_bytes: int = 65536
    mutation_limit: int = 90

    def validate_deployment(self) -> None:
        if self.environment not in ("development", "deployment"):
            raise RuntimeError("CHECKBACK_ENV must be development or deployment")
        if self.mode not in ("mock", "live"):
            raise RuntimeError("TELSTRA_MODE must be mock or live")
        if self.public_demo and self.mode != "mock":
            raise RuntimeError("Public demonstrations require TELSTRA_MODE=mock")
        if self.environment == "deployment" and not self.public_demo and len(self.operator_token) < 32:
            raise RuntimeError("Restricted deployments require an operator token of at least 32 characters")
        if self.ingest_token and len(self.ingest_token) < 32:
            raise RuntimeError("Ingestion tokens must contain at least 32 characters")

    @property
    def operations(self) -> bool:
        return bool(self.fleet_csv) and not self.public_demo

    @property
    def icm_live(self) -> bool:
        return not self.public_demo and self.mode == "live" and bool(self.icm_client_id and self.icm_client_secret)

    @property
    def cc_live(self) -> bool:
        return not self.public_demo and self.mode == "live" and bool(self.cc_base and self.cc_username and self.cc_api_key)

    @property
    def cc_reconnect_live(self) -> bool:
        return self.cc_live and bool(self.cc_license_key and self.cc_password)

    @property
    def live(self) -> bool:
        return not self.public_demo and self.mode == "live" and bool(self.access_token or (self.client_id and self.client_secret))


settings = Settings()
