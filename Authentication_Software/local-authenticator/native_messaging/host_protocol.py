"""Chrome Native Messaging stdin/stdout 4-byte length-prefixed JSON protocol."""

from __future__ import annotations

import json
import struct
import sys
from typing import Any, BinaryIO

MAX_NATIVE_MSG_BYTES = 1024 * 1024  # 1 MiB


class NativeMessagingError(ValueError):
    """Raised on invalid or oversized Native Messaging frames."""


def read_native_message(stream: BinaryIO | None = None) -> dict[str, Any] | None:
    src = stream if stream is not None else sys.stdin.buffer
    raw_len = src.read(4)
    if not raw_len:
        return None
    if len(raw_len) < 4:
        raise NativeMessagingError("Truncated Native Messaging length prefix")
    (msg_len,) = struct.unpack("@I", raw_len)
    if msg_len == 0 or msg_len > MAX_NATIVE_MSG_BYTES:
        raise NativeMessagingError(f"Invalid Native Messaging length: {msg_len}")
    payload = src.read(msg_len)
    if len(payload) < msg_len:
        raise NativeMessagingError("Truncated Native Messaging payload")
    try:
        obj = json.loads(payload.decode("utf-8"))
    except Exception as exc:
        raise NativeMessagingError("Invalid UTF-8/JSON in Native Messaging payload") from exc
    if not isinstance(obj, dict):
        raise NativeMessagingError("Native Messaging payload must be a JSON object")
    return obj


def write_native_message(msg: dict[str, Any], stream: BinaryIO | None = None) -> None:
    dst = stream if stream is not None else sys.stdout.buffer
    encoded = json.dumps(msg, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_NATIVE_MSG_BYTES:
        raise NativeMessagingError("Outgoing Native Messaging frame too large")
    dst.write(struct.pack("@I", len(encoded)))
    dst.write(encoded)
    dst.flush()
