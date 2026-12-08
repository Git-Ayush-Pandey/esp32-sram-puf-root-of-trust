"""Bounded binary serial frame codec for Local Authenticator <-> ESP32 UART communication."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from enum import IntEnum

FRAME_MAGIC = b"\x42\x54"  # "BT"
FRAME_VERSION = 1
HEADER_SIZE = 10  # magic(2) + ver(1) + type(1) + req_id(4) + len(2)
TRAILER_SIZE = 4  # crc32(4)
MAX_PAYLOAD_LEN = 2048


class FrameError(ValueError):
    """Raised on malformed, oversized, or corrupted serial frames."""


class MsgType(IntEnum):
    GET_INFO_REQ = 0x01
    GET_INFO_RESP = 0x02
    DISCOVER_REQ = 0x03
    DISCOVER_RESP = 0x04
    PAIR_BEGIN_REQ = 0x05
    PAIR_BEGIN_RESP = 0x06
    PAIR_COMMIT_REQ = 0x07
    PAIR_COMMIT_RESP = 0x08
    AUTH_REQUEST = 0x09
    AUTH_RESPONSE = 0x0A
    GET_STATUS_REQ = 0x0B
    GET_STATUS_RESP = 0x0C
    REVOKE_PAIRING_REQ = 0x0D
    REVOKE_PAIRING_RESP = 0x0E
    ENROLL_REQ = 0x0F
    ENROLL_RESP = 0x10
    ERROR_RESP = 0x7F


@dataclass(frozen=True)
class SerialFrame:
    msg_type: MsgType
    request_id: int
    payload: bytes
    version: int = FRAME_VERSION


def encode_frame(msg_type: MsgType | int, request_id: int, payload: bytes, version: int = FRAME_VERSION) -> bytes:
    if len(payload) > MAX_PAYLOAD_LEN:
        raise FrameError(f"Payload length {len(payload)} exceeds MAX_PAYLOAD_LEN={MAX_PAYLOAD_LEN}")
    if version != FRAME_VERSION:
        raise FrameError(f"Unsupported frame version {version}")
    body = struct.pack(">BBIH", version, int(msg_type), request_id & 0xFFFFFFFF, len(payload)) + payload
    crc = zlib.crc32(body) & 0xFFFFFFFF
    return FRAME_MAGIC + body + struct.pack(">I", crc)


def decode_frame(raw: bytes) -> SerialFrame:
    if len(raw) < HEADER_SIZE + TRAILER_SIZE:
        raise FrameError("Frame shorter than minimum header+trailer")
    if raw[:2] != FRAME_MAGIC:
        raise FrameError("Invalid frame magic bytes")
    version, msg_type_val, request_id, payload_len = struct.unpack(">BBIH", raw[2:HEADER_SIZE])
    if version != FRAME_VERSION:
        raise FrameError(f"Unsupported frame version {version}")
    if payload_len > MAX_PAYLOAD_LEN:
        raise FrameError(f"Payload length {payload_len} exceeds limit")
    expected_total = HEADER_SIZE + payload_len + TRAILER_SIZE
    if len(raw) != expected_total:
        raise FrameError(f"Frame length mismatch: got {len(raw)}, expected {expected_total}")
    body = raw[2 : HEADER_SIZE + payload_len]
    crc_actual = zlib.crc32(body) & 0xFFFFFFFF
    crc_expected = struct.unpack(">I", raw[HEADER_SIZE + payload_len : expected_total])[0]
    if crc_actual != crc_expected:
        raise FrameError("CRC-32 mismatch")
    try:
        msg_type = MsgType(msg_type_val)
    except ValueError as exc:
        raise FrameError(f"Unknown message type 0x{msg_type_val:02x}") from exc
    return SerialFrame(
        msg_type=msg_type,
        request_id=request_id,
        payload=raw[HEADER_SIZE : HEADER_SIZE + payload_len],
        version=version,
    )


def read_frame_from_stream(read_fn, max_sync_bytes: int = 4096) -> SerialFrame:
    """Read a single length-prefixed serial frame using `read_fn(n) -> bytes`."""
    # Sync on magic bytes 0x42 0x54 with bounded garbage tolerance (handles 0x42 0x42 0x54 and false "BT" text hits)
    synced = 0
    while synced < max_sync_bytes:
        b1 = read_fn(1)
        if not b1:
            raise FrameError("Timeout/EOF waiting for frame magic")
        synced += len(b1)
        found = False
        while b1[:1] == FRAME_MAGIC[:1] and synced < max_sync_bytes:
            b2 = read_fn(1)
            if not b2:
                raise FrameError("Timeout/EOF waiting for second magic byte")
            synced += len(b2)
            if b2[:1] == FRAME_MAGIC[1:]:
                found = True
                break
            b1 = b2
        if not found:
            continue

        hdr_rest = read_fn(HEADER_SIZE - 2)
        if len(hdr_rest) != HEADER_SIZE - 2:
            raise FrameError("Truncated frame header")
        synced += len(hdr_rest)
        version, msg_type_val, _request_id, payload_len = struct.unpack(">BBIH", hdr_rest)
        if version != FRAME_VERSION or payload_len > MAX_PAYLOAD_LEN:
            # False magic match inside preceding text/boot log noise; continue resyncing
            continue

        rest = read_fn(payload_len + TRAILER_SIZE)
        if len(rest) != payload_len + TRAILER_SIZE:
            raise FrameError("Truncated frame payload/trailer")

        full_frame = FRAME_MAGIC + hdr_rest + rest
        return decode_frame(full_frame)

    raise FrameError("Exceeded max sync bytes without finding frame magic")
