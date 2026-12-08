"""Local Authenticator configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


@dataclass
class LAConfig:
    idp_wss_url: str = os.environ.get("BTP3_IDP_WSS_URL", "wss://127.0.0.1:8444/agent/v1")
    idp_http_url: str = os.environ.get("BTP3_IDP_ISSUER", "https://127.0.0.1:8443")
    ca_file: str | None = os.environ.get("BTP3_CA_FILE", str(BASE_DIR / "data" / "certs" / "ca.crt"))
    use_tls: bool = os.environ.get("BTP3_USE_TLS", "1") == "1"
    keystore_path: str = os.environ.get("BTP3_LA_KEYSTORE", str(BASE_DIR / "data" / "la_keystore.json"))
    use_os_keychain: bool = os.environ.get("BTP3_USE_OS_KEYCHAIN", "0") == "1"
    explicit_serial_ports: list[str] = field(
        default_factory=lambda: [
            p.strip() for p in os.environ.get("BTP3_SERIAL_PORTS", "").split(",") if p.strip()
        ]
    )
    serial_baudrate: int = int(os.environ.get("BTP3_BAUDRATE", "115200"))
    serial_timeout: float = float(os.environ.get("BTP3_SERIAL_TIMEOUT", "5.0"))
    disable_serial_scan: bool = os.environ.get("BTP3_DISABLE_SERIAL_SCAN", "0") == "1"
    reconnect_base_delay: float = 0.5
    reconnect_max_delay: float = 15.0
