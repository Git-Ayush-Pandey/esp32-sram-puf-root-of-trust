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
    PUF_MAGIC,
    PUF_PROTOCOL_VERSION,
    PUF_A_SIZE,
    PUF_C_SIZE,
    TOTAL_PUF_SIZE,
)

from protocol.framing import (
    MSG_READ_ALL,
    REGION_ALL,
    REGION_A,
    REGION_C,
    crc32_ieee,
)


HEADER_LEN = 22
CRC_LEN = 4
CHUNK_SIZE = 1024


def make_read_all(measurement_id: int) -> bytes:
    header = struct.pack(
        "<IBBBBIIIH",
        PUF_MAGIC,
        PUF_PROTOCOL_VERSION,
        MSG_READ_ALL,
        REGION_ALL,
        0,
        measurement_id,
        0,
        1,
        0,
    )

    crc = crc32_ieee(header)
    return header + struct.pack("<I", crc)


def main():
    parser = argparse.ArgumentParser(
        description="Test ESP32 SRAM-PUF READ_ALL command."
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

    parser.add_argument(
        "--measurement-id",
        type=int,
        default=1,
        help="Measurement ID (default: 1)",
    )

    args = parser.parse_args()

    expected = {
        REGION_A: PUF_A_SIZE,
        REGION_C: PUF_C_SIZE,
    }

    total_expected_frames = TOTAL_PUF_SIZE // CHUNK_SIZE

    received = {
        REGION_A: {},
        REGION_C: {},
    }

    s = serial.Serial(
        args.port,
        args.baud,
        timeout=0.2,
    )

    time.sleep(1)

    discarded = s.read(8192)
    print("Discarded startup bytes:", len(discarded))

    cmd = make_read_all(args.measurement_id)

    print("READ_ALL request:", cmd.hex(" "))

    s.write(cmd)
    s.flush()

    print(
        f"READ_ALL sent. Waiting for {TOTAL_PUF_SIZE / 1024:.0f} KiB stream..."
    )

    buf = bytearray()
    deadline = time.time() + 60

    valid_frames = 0
    crc_errors = 0
    unexpected_frames = 0

    while time.time() < deadline:

        chunk = s.read(4096)

        if chunk:
            buf.extend(chunk)

        while True:

            if len(buf) < HEADER_LEN:
                break

            magic_bytes = struct.pack("<I", PUF_MAGIC)
            pos = buf.find(magic_bytes)

            if pos < 0:
                if len(buf) > 3:
                    del buf[:-3]
                break

            if pos > 0:
                del buf[:pos]

            if len(buf) < HEADER_LEN:
                break

            (
                magic,
                version,
                msg_type,
                region,
                reserved,
                mid,
                seq,
                total,
                payload_len,
            ) = struct.unpack(
                "<IBBBBIIIH",
                buf[:HEADER_LEN],
            )

            frame_len = HEADER_LEN + payload_len + CRC_LEN

            if len(buf) < frame_len:
                break

            frame = bytes(buf[:frame_len])
            del buf[:frame_len]

            payload = frame[
                HEADER_LEN:HEADER_LEN + payload_len
            ]

            rx_crc = struct.unpack(
                "<I",
                frame[
                    HEADER_LEN + payload_len:frame_len
                ],
            )[0]

            calc_crc = crc32_ieee(
                frame[:HEADER_LEN + payload_len]
            )

            if calc_crc != rx_crc:
                crc_errors += 1
                print(
                    f"CRC ERROR: region={hex(region)} "
                    f"seq={seq} "
                    f"expected={calc_crc:08X} "
                    f"received={rx_crc:08X}"
                )
                continue

            if magic != PUF_MAGIC:
                unexpected_frames += 1
                continue

            if version != PUF_PROTOCOL_VERSION:
                print(
                    f"VERSION ERROR: device={version}, "
                    f"host={PUF_PROTOCOL_VERSION}"
                )
                unexpected_frames += 1
                continue

            if msg_type != MSG_READ_ALL:
                unexpected_frames += 1
                continue

            if region not in received:
                unexpected_frames += 1
                print(
                    f"Unexpected region: 0x{region:02X}"
                )
                continue

            if mid != args.measurement_id:
                print(
                    f"Measurement ID mismatch: "
                    f"device={mid}, expected={args.measurement_id}"
                )
                unexpected_frames += 1
                continue

            received[region][seq] = payload
            valid_frames += 1

            name = {
                REGION_A: "A",
                REGION_C: "C",
            }[region]

            if (
                valid_frames % 16 == 0
                or valid_frames == total_expected_frames
            ):
                print(
                    f"  Frame {valid_frames:3d}/"
                    f"{total_expected_frames} "
                    f"(Region {name}, seq {seq}, "
                    f"{len(payload)} bytes)"
                )

            if valid_frames >= total_expected_frames:
                break

        if valid_frames >= total_expected_frames:
            break

    s.close()

    print()

    if valid_frames != total_expected_frames:
        print(
            f"[TIMEOUT] Valid frames: "
            f"{valid_frames}/{total_expected_frames}"
        )
    else:
        print(
            f"[SUCCESS] ALL {total_expected_frames} "
            f"FRAMES RECEIVED"
        )

    print()
    print("READOUT SUMMARY")
    print("------------------------------")

    total_bytes = 0
    all_ok = True

    for region, size in expected.items():

        name = {
            REGION_A: "A",
            REGION_C: "C",
        }[region]

        received_bytes = sum(
            len(payload)
            for payload in received[region].values()
        )

        total_bytes += received_bytes

        expected_frames = size // CHUNK_SIZE
        actual_frames = len(received[region])

        print(
            f"Region {name}: "
            f"{received_bytes}/{size} bytes | "
            f"{actual_frames}/{expected_frames} frames"
        )

        if received_bytes != size:
            all_ok = False

        if actual_frames != expected_frames:
            all_ok = False

    print()
    print(f"Total bytes: {total_bytes}/{TOTAL_PUF_SIZE}")
    print(f"CRC errors: {crc_errors}")
    print(f"Unexpected frames: {unexpected_frames}")

    if total_bytes != TOTAL_PUF_SIZE:
        all_ok = False

    if crc_errors != 0:
        all_ok = False

    if unexpected_frames != 0:
        all_ok = False

    if valid_frames != total_expected_frames:
        all_ok = False

    if all_ok:
        print()
        print("RESULT: READ_ALL TEST PASSED")
    else:
        print()
        print("RESULT: READ_ALL TEST FAILED")
        raise SystemExit(1)


if __name__ == "__main__":
    main()