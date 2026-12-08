"""Validation schemas for IDP WebSocket messages."""

from __future__ import annotations

from typing import Any

ALLOWED_IDP_WS_TYPES = {
    "DISCOVERY_PROOF_CHALLENGE",
    "START_DISCOVERY",
    "AGENT_STATUS",
    "DISCOVERY_REPORT",
    "ENROLL_USB_DEVICE",
    "ENROLL_USB_RESULT",
    "SYNC_IDP_KEY",
    "SYNC_IDP_KEY_RESULT",
    "AUTH_CHALLENGE_PACKAGE",
    "AUTH_RESULT",
    "ERROR",
}


def validate_idp_ws_message(msg: dict[str, Any]) -> None:
    if not isinstance(msg, dict):
        raise ValueError("WS message must be JSON object")
    if msg.get("protocol_version") != 1:
        raise ValueError("Unsupported protocol_version")
    mtype = msg.get("message_type")
    if mtype not in ALLOWED_IDP_WS_TYPES:
        raise ValueError(f"Unknown or disallowed message_type: {mtype}")
    if not isinstance(msg.get("payload"), dict):
        raise ValueError("Message payload must be an object")
