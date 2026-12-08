"""Correlation state for active browser discovery_session_id and transaction_id."""

from __future__ import annotations

import threading
import time


class OIDCSessionTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active_discovery_session_id: str | None = None
        self._updated_at: float = 0.0

    def set_discovery_session(self, dsid: str) -> None:
        with self._lock:
            self._active_discovery_session_id = dsid
            self._updated_at = time.time()

    def get_discovery_session(self) -> str | None:
        with self._lock:
            return self._active_discovery_session_id
