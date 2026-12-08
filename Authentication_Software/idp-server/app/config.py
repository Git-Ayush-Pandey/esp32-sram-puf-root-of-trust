"""IDP Server configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass
class IDPConfig:
    host: str = os.environ.get("BTP3_IDP_HOST", "127.0.0.1")
    http_port: int = int(os.environ.get("BTP3_IDP_PORT", "8443"))
    wss_port: int = int(os.environ.get("BTP3_IDP_WSS_PORT", "8444"))
    use_tls: bool = os.environ.get("BTP3_USE_TLS", "1") == "1"
    http_use_tls: bool | None = None
    issuer: str = ""
    wss_url: str = ""
    db_path: str = os.environ.get("BTP3_IDP_DB", str(BASE_DIR / "data" / "idp.sqlite3"))
    keys_dir: str = os.environ.get("BTP3_KEYS_DIR", str(BASE_DIR / "data" / "keys"))
    certs_dir: str = os.environ.get("BTP3_CERTS_DIR", str(BASE_DIR / "data" / "certs"))
    challenge_ttl_seconds: int = 120
    discovery_ttl_seconds: int = 300
    rate_limit_max_requests: int = 60
    rate_limit_window_seconds: int = 60
    enable_demo_agent_discovery: bool = os.environ.get("BTP3_DEMO_AUTO_DISCOVER", "0") == "1"
    device_mode: str = os.environ.get("BTP3_DEVICE_MODE", "simulator")
    demo_url: str = os.environ.get("BTP3_DEMO_URL", "")
    allowed_extension_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        effective_http_tls = self.use_tls if self.http_use_tls is None else self.http_use_tls
        scheme = "https" if effective_http_tls else "http"
        ws_scheme = "wss" if self.use_tls else "ws"
        if not self.issuer:
            self.issuer = os.environ.get("BTP3_IDP_ISSUER", f"{scheme}://{self.host}:{self.http_port}")
        if not self.wss_url:
            self.wss_url = os.environ.get("BTP3_IDP_WSS_URL", f"{ws_scheme}://{self.host}:{self.wss_port}/agent/v1")
