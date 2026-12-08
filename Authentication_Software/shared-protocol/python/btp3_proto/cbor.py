"""Deterministic CBOR (RFC 8949 Section 4.2) encoder/decoder and canonical BTP3 challenge helpers."""

from __future__ import annotations

import struct
from typing import Any


class CBORError(ValueError):
    """Raised on invalid or non-canonical CBOR input."""


def _encode_head(major: int, val: int) -> bytes:
    if val < 0:
        raise CBORError("Negative head value")
    prefix = major << 5
    if val < 24:
        return bytes([prefix | val])
    if val <= 0xFF:
        return bytes([prefix | 24, val])
    if val <= 0xFFFF:
        return struct.pack(">BH", prefix | 25, val)
    if val <= 0xFFFFFFFF:
        return struct.pack(">BI", prefix | 26, val)
    if val <= 0xFFFFFFFFFFFFFFFF:
        return struct.pack(">BQ", prefix | 27, val)
    raise CBORError("Integer too large for 64-bit CBOR")


def dumps(obj: Any) -> bytes:
    """Encode supported Python types into deterministic CBOR bytes (RFC 8949 Sec 4.2)."""
    if obj is False:
        return b"\xf4"
    if obj is True:
        return b"\xf5"
    if obj is None:
        return b"\xf6"
    if isinstance(obj, int):
        if obj >= 0:
            return _encode_head(0, obj)
        return _encode_head(1, -1 - obj)
    if isinstance(obj, (bytes, bytearray)):
        raw = bytes(obj)
        return _encode_head(2, len(raw)) + raw
    if isinstance(obj, str):
        encoded = obj.encode("utf-8")
        return _encode_head(3, len(encoded)) + encoded
    if isinstance(obj, (list, tuple)):
        parts = [_encode_head(4, len(obj))]
        for item in obj:
            parts.append(dumps(item))
        return b"".join(parts)
    if isinstance(obj, dict):
        # Deterministic CBOR sorts map keys by bytewise lexicographical order of their encoded bytes.
        encoded_pairs = []
        for k, v in obj.items():
            kb = dumps(k)
            vb = dumps(v)
            encoded_pairs.append((kb, vb))
        encoded_pairs.sort(key=lambda pair: pair[0])
        for idx in range(1, len(encoded_pairs)):
            if encoded_pairs[idx][0] == encoded_pairs[idx - 1][0]:
                raise CBORError("Duplicate CBOR map key")
        parts = [_encode_head(5, len(encoded_pairs))]
        for kb, vb in encoded_pairs:
            parts.append(kb)
            parts.append(vb)
        return b"".join(parts)
    raise CBORError(f"Unsupported type for deterministic CBOR: {type(obj).__name__}")


def _read_uint(data: bytes, pos: int, ai: int) -> tuple[int, int]:
    if ai < 24:
        return ai, pos
    if ai == 24:
        if pos + 1 > len(data):
            raise CBORError("Truncated CBOR 1-byte uint")
        val = data[pos]
        if val < 24:
            raise CBORError("Non-canonical CBOR uint encoding")
        return val, pos + 1
    if ai == 25:
        if pos + 2 > len(data):
            raise CBORError("Truncated CBOR 2-byte uint")
        val = struct.unpack(">H", data[pos : pos + 2])[0]
        if val <= 0xFF:
            raise CBORError("Non-canonical CBOR uint encoding")
        return val, pos + 2
    if ai == 26:
        if pos + 4 > len(data):
            raise CBORError("Truncated CBOR 4-byte uint")
        val = struct.unpack(">I", data[pos : pos + 4])[0]
        if val <= 0xFFFF:
            raise CBORError("Non-canonical CBOR uint encoding")
        return val, pos + 4
    if ai == 27:
        if pos + 8 > len(data):
            raise CBORError("Truncated CBOR 8-byte uint")
        val = struct.unpack(">Q", data[pos : pos + 8])[0]
        if val <= 0xFFFFFFFF:
            raise CBORError("Non-canonical CBOR uint encoding")
        return val, pos + 8
    raise CBORError(f"Unsupported CBOR additional info {ai}")


def _decode_item(data: bytes, pos: int) -> tuple[Any, int]:
    if pos >= len(data):
        raise CBORError("Unexpected end of CBOR data")
    initial = data[pos]
    pos += 1
    major = initial >> 5
    ai = initial & 0x1F

    if major == 0:
        val, pos = _read_uint(data, pos, ai)
        return val, pos
    if major == 1:
        val, pos = _read_uint(data, pos, ai)
        return -1 - val, pos
    if major == 2:
        length, pos = _read_uint(data, pos, ai)
        if pos + length > len(data):
            raise CBORError("Truncated CBOR byte string")
        return data[pos : pos + length], pos + length
    if major == 3:
        length, pos = _read_uint(data, pos, ai)
        if pos + length > len(data):
            raise CBORError("Truncated CBOR text string")
        try:
            return data[pos : pos + length].decode("utf-8"), pos + length
        except UnicodeDecodeError as exc:
            raise CBORError("Invalid UTF-8 in CBOR text string") from exc
    if major == 4:
        count, pos = _read_uint(data, pos, ai)
        items = []
        for _ in range(count):
            item, pos = _decode_item(data, pos)
            items.append(item)
        return items, pos
    if major == 5:
        count, pos = _read_uint(data, pos, ai)
        result = {}
        prev_key_bytes = None
        for _ in range(count):
            k_start = pos
            key, pos = _decode_item(data, pos)
            k_bytes = data[k_start:pos]
            if prev_key_bytes is not None and k_bytes <= prev_key_bytes:
                raise CBORError("Non-canonical CBOR map key ordering or duplicate key")
            prev_key_bytes = k_bytes
            val, pos = _decode_item(data, pos)
            result[key] = val
        return result, pos
    if major == 7:
        if ai == 20:
            return False, pos
        if ai == 21:
            return True, pos
        if ai == 22:
            return None, pos
        raise CBORError(f"Unsupported CBOR simple value {ai}")
    raise CBORError(f"Unsupported CBOR major type {major}")


def loads(data: bytes) -> Any:
    """Decode deterministic CBOR bytes, rejecting trailing bytes and non-canonical forms."""
    if not isinstance(data, (bytes, bytearray)):
        raise CBORError("CBOR input must be bytes")
    raw = bytes(data)
    val, pos = _decode_item(raw, 0)
    if pos != len(raw):
        raise CBORError("Trailing bytes after CBOR root item")
    return val


CHALLENGE_FIELD_KEYS = {
    1: "protocol_version",
    2: "message_type",
    3: "credential_id",
    4: "transaction_id",
    5: "nonce",
    6: "issuer",
    7: "rp_client_id",
    8: "issued_at",
    9: "expires_at",
    10: "host_key_id",
    11: "idp_signing_kid",
}


def encode_challenge(challenge: dict[str, Any]) -> bytes:
    """Encode logical challenge fields into canonical deterministic CBOR bytes."""
    canonical_map = {
        1: int(challenge["protocol_version"]),
        2: str(challenge["message_type"]),
        3: str(challenge["credential_id"]),
        4: str(challenge["transaction_id"]),
        5: bytes(challenge["nonce"]),
        6: str(challenge["issuer"]),
        7: str(challenge["rp_client_id"]),
        8: int(challenge["issued_at"]),
        9: int(challenge["expires_at"]),
        10: str(challenge["host_key_id"]),
        11: str(challenge["idp_signing_kid"]),
    }
    if len(canonical_map[5]) != 32:
        raise CBORError("Challenge nonce must be exactly 32 bytes")
    if canonical_map[1] != 1:
        raise CBORError("Unsupported protocol_version in challenge")
    if canonical_map[2] != "AUTH_CHALLENGE":
        raise CBORError("Invalid message_type in challenge")
    return dumps(canonical_map)


def decode_challenge(challenge_bytes: bytes) -> dict[str, Any]:
    """Decode canonical challenge CBOR bytes back into logical fields."""
    raw_map = loads(challenge_bytes)
    if not isinstance(raw_map, dict):
        raise CBORError("Challenge CBOR root must be a map")
    if set(raw_map.keys()) != set(CHALLENGE_FIELD_KEYS.keys()):
        raise CBORError("Challenge CBOR missing or unexpected fields")
    decoded = {name: raw_map[k] for k, name in CHALLENGE_FIELD_KEYS.items()}
    if not isinstance(decoded["protocol_version"], int) or decoded["protocol_version"] != 1:
        raise CBORError("Invalid protocol_version")
    if decoded["message_type"] != "AUTH_CHALLENGE":
        raise CBORError("Invalid message_type")
    if not isinstance(decoded["nonce"], bytes) or len(decoded["nonce"]) != 32:
        raise CBORError("Invalid nonce length")
    if not isinstance(decoded["issued_at"], int) or not isinstance(decoded["expires_at"], int):
        raise CBORError("Timestamps must be integers")
    return decoded
