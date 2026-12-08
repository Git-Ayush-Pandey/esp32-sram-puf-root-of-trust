"""Strict validation for messages coming from the Chrome extension."""

from __future__ import annotations

from typing import Any

ALLOWED_EXT_MSG_TYPES = {"START_DISCOVERY", "GET_AGENT_STATUS"}


def validate_extension_message(msg: dict[str, Any]) -> tuple[bool, str | None]:
    if not isinstance(msg, dict):
        return False, "Message must be an object"
    if msg.get("protocol_version") != 1:
        return False, "Unsupported protocol_version"
    mtype = msg.get("type")
    if mtype not in ALLOWED_EXT_MSG_TYPES:
        return False, f"Disallowed message type: {mtype}"
    if mtype == "START_DISCOVERY":
        dsid = msg.get("discovery_session_id")
        if not isinstance(dsid, str) or not dsid or len(dsid) > 128:
            return False, "Invalid discovery_session_id"
    return True, None
