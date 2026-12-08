from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

MAGIC = 0xAA55DEAD
VERSION = 2

MSG_INFO = 0x01
MSG_READY = 0x02
MSG_PING = 0x03
MSG_READ_ALL = 0x11
MSG_SLEEP = 0x20
MSG_RESET = 0x21
MSG_ERROR = 0x7F

REGION_A = 0x0A
REGION_B = 0x0B
REGION_C = 0x0C
REGION_ALL = 0xFF

# 22-byte header:
# magic(4), version(1), type(1), region(1), reserved(1),
# measurement_id(4), sequence(4), total_chunks(4), payload_len(2)
HEADER = struct.Struct("<IBBBBIIIH")
CRC = struct.Struct("<I")

MAX_PAYLOAD = 1024
MAX_FRAME = HEADER.size + MAX_PAYLOAD + CRC.size


@dataclass(frozen=True)
class Frame:
    msg_type: int
    region: int
    measurement_id: int
    sequence: int
    total_chunks: int
    payload: bytes


def crc32_ieee(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def encode_frame(frame: Frame) -> bytes:
    if len(frame.payload) > MAX_PAYLOAD:
        raise ValueError("payload too large")

    header = HEADER.pack(
        MAGIC,
        VERSION,
        frame.msg_type,
        frame.region,
        0,
        frame.measurement_id,
        frame.sequence,
        frame.total_chunks,
        len(frame.payload),
    )
    return header + frame.payload + CRC.pack(
        crc32_ieee(header + frame.payload)
    )


def decode_frame(buf: bytes) -> Frame:
    if len(buf) < HEADER.size + CRC.size:
        raise ValueError("frame too short")

    (
        magic,
        version,
        msg_type,
        region,
        _reserved,
        measurement_id,
        sequence,
        total_chunks,
        payload_len,
    ) = HEADER.unpack_from(buf, 0)

    if magic != MAGIC:
        raise ValueError(f"bad magic: 0x{magic:08X}")
    if version != VERSION:
        raise ValueError(f"unsupported protocol version: {version}")

    expected = HEADER.size + payload_len + CRC.size
    if len(buf) != expected:
        raise ValueError(
            f"bad frame length: got {len(buf)}, expected {expected}"
        )

    payload_start = HEADER.size
    payload_end = payload_start + payload_len
    payload = buf[payload_start:payload_end]

    (received_crc,) = CRC.unpack_from(buf, payload_end)
    calculated = crc32_ieee(buf[:payload_end])
    if received_crc != calculated:
        raise ValueError(
            f"CRC mismatch: received 0x{received_crc:08X}, "
            f"calculated 0x{calculated:08X}"
        )

    return Frame(
        msg_type=msg_type,
        region=region,
        measurement_id=measurement_id,
        sequence=sequence,
        total_chunks=total_chunks,
        payload=payload,
    )
