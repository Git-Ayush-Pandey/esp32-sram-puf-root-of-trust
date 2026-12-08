import argparse
import struct
import sys
import time
from pathlib import Path

import serial

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from common.config import (
    MEMORY_MAP_REVISION,
    PUF_MAGIC,
    PUF_PROTOCOL_VERSION,
    PUF_A_START,
    PUF_A_SIZE,
    PUF_C_START,
    PUF_C_SIZE,
)

from protocol.framing import MSG_INFO, REGION_ALL, crc32_ieee


HEADER_FORMAT = "<IBBBBIIIH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
CRC_SIZE = 4


def fail(message):
    print(f"[FAIL] {message}")
    raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Test ESP32 SRAM-PUF INFO handshake."
    )

    parser.add_argument(
        "--port",
        default="COM3",
        help="Serial port (default: COM3)",
    )

    parser.add_argument(
        "--baud",
        type=int,
        default=115200,
        help="Baud rate (default: 115200)",
    )

    args = parser.parse_args()

    s = serial.Serial()
    s.port = args.port
    s.baudrate = args.baud
    s.timeout = 0.5
    s.dtr = False
    s.rts = False

    print(f"Opening {args.port} at {args.baud} baud...")
    s.open()

    time.sleep(1)

    startup = s.read(8192)
    print("Startup bytes read:", len(startup))

    header = struct.pack(
        HEADER_FORMAT,
        PUF_MAGIC,
        PUF_PROTOCOL_VERSION,
        MSG_INFO,
        REGION_ALL,
        0,
        0,
        0,
        1,
        0,
    )

    crc = crc32_ieee(header)
    packet = header + struct.pack("<I", crc)

    print("Sending INFO request...")
    s.write(packet)
    s.flush()

    data = bytearray()
    deadline = time.time() + 5

    while time.time() < deadline:
        chunk = s.read(4096)

        if chunk:
            data.extend(chunk)

            if len(data) >= HEADER_SIZE + CRC_SIZE:
                magic_bytes = struct.pack("<I", PUF_MAGIC)

                if magic_bytes in data:
                    pos = data.find(magic_bytes)

                    if len(data) >= pos + HEADER_SIZE:
                        plen = struct.unpack_from(
                            "<H",
                            data,
                            pos + 20,
                        )[0]

                        needed = pos + HEADER_SIZE + plen + CRC_SIZE

                        if len(data) >= needed:
                            break

    s.close()

    print("Response total bytes:", len(data))

    magic_bytes = struct.pack("<I", PUF_MAGIC)

    if magic_bytes not in data:
        print("[FAIL] INFO magic not found.")
        print("Raw response (HEX):", data[:128].hex(" "))
        raise SystemExit(1)

    pos = data.find(magic_bytes)

    if len(data) < pos + HEADER_SIZE + CRC_SIZE:
        fail("Response shorter than minimum frame size.")

    frame = data[pos:]

    (
        magic,
        version,
        message_type,
        region,
        reserved,
        measurement_id,
        sequence,
        total_chunks,
        payload_len,
    ) = struct.unpack_from(
        HEADER_FORMAT,
        frame,
        0,
    )

    print(f"MAGIC FOUND at byte offset {pos}")
    print(f"Version       : {version}")
    print(f"Type          : 0x{message_type:02X}")
    print(f"Region        : 0x{region:02X}")
    print(f"Payload length: {payload_len}")

    if magic != PUF_MAGIC:
        fail(f"Unexpected magic: 0x{magic:08X}")

    if version != PUF_PROTOCOL_VERSION:
        fail(
            f"Protocol version mismatch: "
            f"device={version}, host={PUF_PROTOCOL_VERSION}"
        )

    if message_type != MSG_INFO:
        fail(f"Unexpected message type: 0x{message_type:02X}")

    if region != REGION_ALL:
        fail(f"Unexpected region: 0x{region:02X}")

    frame_size = HEADER_SIZE + payload_len + CRC_SIZE

    if len(frame) < frame_size:
        fail(
            f"Incomplete frame: got {len(frame)} bytes, "
            f"need {frame_size}"
        )

    payload = frame[
        HEADER_SIZE:HEADER_SIZE + payload_len
    ]

    received_crc = struct.unpack_from(
        "<I",
        frame,
        HEADER_SIZE + payload_len,
    )[0]

    calculated_crc = crc32_ieee(
        frame[:HEADER_SIZE + payload_len]
    )

    print(f"CRC received  : 0x{received_crc:08X}")
    print(f"CRC calculated: 0x{calculated_crc:08X}")

    if received_crc != calculated_crc:
        fail("CRC mismatch.")

    # ------------------------------------------------------------------
    # Decode INFO payload.
    # ------------------------------------------------------------------

    minimum_payload = 6 + 1 + 2 + 4 + 4 + 1 + 1 + 1 + 16

    if len(payload) < minimum_payload:
        fail("INFO payload is shorter than expected.")

    offset = 0

    mac = payload[offset:offset + 6]
    offset += 6

    chip_revision = payload[offset]
    offset += 1

    cpu_mhz = struct.unpack_from("<H", payload, offset)[0]
    offset += 2

    boot_counter = struct.unpack_from(
        "<I",
        payload,
        offset,
    )[0]
    offset += 4

    sleep_counter = struct.unpack_from(
        "<I",
        payload,
        offset,
    )[0]
    offset += 4

    reset_reason = payload[offset]
    offset += 1

    wakeup_cause = payload[offset]
    offset += 1

    fw_len = payload[offset]
    offset += 1

    if offset + fw_len + 16 > len(payload):
        fail("INFO payload has an invalid firmware-string length.")
    firmware = payload[
        offset:offset + fw_len
    ].decode(
        "ascii",
        errors="replace",
    )

    offset += fw_len

    (
        a_start,
        a_size,
        c_start,
        c_size,
    ) = struct.unpack_from(
        "<IIII",
        payload,
        offset,
    )

    print()
    print("INFO DEVICE")
    print("------------------------------")
    print(
        "MAC            :",
        ":".join(f"{b:02X}" for b in mac),
    )
    print("Chip revision  :", chip_revision)
    print("CPU frequency  :", f"{cpu_mhz} MHz")
    print("Boot counter   :", boot_counter)
    print("Sleep counter  :", sleep_counter)
    print("Reset reason   :", reset_reason)
    print("Wakeup cause   :", wakeup_cause)
    print("Firmware       :", firmware)

    print()
    print("DEVICE MEMORY MAP")
    print("------------------------------")

    print(
        f"A: 0x{a_start:08X}  "
        f"size={a_size} bytes ({a_size / 1024:.0f} KiB)"
    )


    print(
        f"C: 0x{c_start:08X}  "
        f"size={c_size} bytes ({c_size / 1024:.0f} KiB)"
    )

    print()
    print("HOST EXPECTATIONS")
    print("------------------------------")

    print(
        "Memory map revision:",
        MEMORY_MAP_REVISION,
    )

    expected = [
        ("A start", a_start, PUF_A_START),
        ("A size", a_size, PUF_A_SIZE),
        ("C start", c_start, PUF_C_START),
        ("C size", c_size, PUF_C_SIZE),
    ]

    all_ok = True

    for name, actual, expected_value in expected:
        if actual == expected_value:
            print(f"[PASS] {name}: {actual:#010x}")
        else:
            print(
                f"[FAIL] {name}: "
                f"device={actual:#010x}, "
                f"host={expected_value:#010x}"
            )
            all_ok = False

    # B must be completely removed from the v2.3 device map.

    expected_fw = "esp32_puf_acquisition_v2.3_96k"

    if firmware == expected_fw:
        print(
            f"[PASS] Firmware identity: {firmware}"
        )
    else:
        print(
            f"[FAIL] Firmware identity: "
            f"expected={expected_fw}, actual={firmware}"
        )
        all_ok = False

    if received_crc == calculated_crc:
        print("[PASS] INFO frame CRC")
    else:
        all_ok = False

    if all_ok:
        print()
        print("RESULT: INFO TEST PASSED")
    else:
        print()
        print("RESULT: INFO TEST FAILED")
        raise SystemExit(1)


if __name__ == "__main__":
    main()