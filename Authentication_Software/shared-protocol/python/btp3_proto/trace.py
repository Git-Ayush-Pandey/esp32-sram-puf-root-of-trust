"""Shared high-precision trace helpers for Systematic Architecture of Logs."""

from __future__ import annotations

from datetime import datetime, timezone
import time
from typing import Any
import uuid


def format_ns_iso(created_at_ns: int | None = None) -> tuple[int, str]:
    """Return (epoch_ns, RFC 3339 nanosecond UTC ISO-8601 timestamp string)."""
    ns = int(created_at_ns) if created_at_ns is not None else time.time_ns()
    sec, rem_ns = divmod(ns, 1_000_000_000)
    dt = datetime.fromtimestamp(sec, tz=timezone.utc)
    return ns, f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{rem_ns:09d}Z"


def build_trace_event(
    *,
    stage: str,
    layer: str,
    source_component: str,
    target_component: str,
    channel: str,
    message_type: str,
    summary: str,
    trace_id: str = "",
    discovery_session_id: str = "",
    transaction_id: str = "",
    credential_id: str = "",
    outcome: str = "ok",
    duration_ms: float | None = None,
    payload: dict[str, Any] | None = None,
    created_at_ns: int | None = None,
) -> dict[str, Any]:
    ns, ts_iso = format_ns_iso(created_at_ns)
    lid = f"pl_{uuid.uuid4().hex[:20]}"
    eff_trace = str(trace_id or discovery_session_id or transaction_id or lid)
    return {
        "log_id": lid,
        "trace_id": eff_trace,
        "discovery_session_id": str(discovery_session_id or ""),
        "transaction_id": str(transaction_id or ""),
        "credential_id": str(credential_id or ""),
        "stage": str(stage),
        "layer": str(layer),
        "source_component": str(source_component),
        "target_component": str(target_component),
        "channel": str(channel),
        "message_type": str(message_type),
        "outcome": str(outcome),
        "duration_ms": float(duration_ms) if duration_ms is not None else None,
        "summary": str(summary),
        "payload": dict(payload or {}),
        "created_at_ns": ns,
        "timestamp_iso": ts_iso,
    }
