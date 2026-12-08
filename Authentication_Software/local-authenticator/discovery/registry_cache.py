"""Non-authoritative local cache mapping discovered credential_id -> serial port."""

from __future__ import annotations

import threading
from device_protocol.esp32_client import DiscoveredESP32


class RegistryCache:
    """Ephemeral, non-authoritative mapping from credential_id to serial port."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._by_cred: dict[str, DiscoveredESP32] = {}

    def update(self, devices: list[DiscoveredESP32]) -> None:
        with self._lock:
            self._by_cred = {d.credential_id: d for d in devices}

    def upsert_by_port(self, dev: DiscoveredESP32) -> None:
        with self._lock:
            stale_creds = [cid for cid, existing in self._by_cred.items() if existing.port == dev.port]
            for cid in stale_creds:
                self._by_cred.pop(cid, None)
            self._by_cred[dev.credential_id] = dev

    def get(self, credential_id: str) -> DiscoveredESP32 | None:
        with self._lock:
            return self._by_cred.get(credential_id)

    def all_devices(self) -> list[DiscoveredESP32]:
        with self._lock:
            return list(self._by_cred.values())
