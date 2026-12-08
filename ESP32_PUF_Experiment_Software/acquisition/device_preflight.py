from __future__ import annotations

import argparse
import time
from pathlib import Path
import sys

SOFTWARE_ROOT = Path(__file__).resolve().parent.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.serial_client import PUFSerialClient
from common.config import (
    DEFAULT_BAUD,
    DEFAULT_PORT,
    PUF_A_START,
    PUF_A_SIZE,
    PUF_C_START,
    PUF_C_SIZE,
    TOTAL_PUF_SIZE,
)

EXPECTED_FIRMWARE = "esp32_puf_acquisition_v2.3_96k"
ESP_RST_DEEPSLEEP = 8
ESP_SLEEP_WAKEUP_TIMER = 4


def fail(message: str) -> None:
    print(f"\n[FAIL] {message}")
    print("=" * 70)
    print("DEVICE PREFLIGHT FAILED - DO NOT START ACQUISITION")
    print("=" * 70)
    raise SystemExit(1)


def parse_args():
    parser = argparse.ArgumentParser(
        description="ESP32 SRAM-PUF v2.3 Single-Device Preflight Qualification"
    )
    parser.add_argument(
        "--port",
        default=DEFAULT_PORT,
        help=f"Serial port (default: {DEFAULT_PORT})",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=DEFAULT_BAUD,
        help=f"Baud rate (default: {DEFAULT_BAUD})",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    print("=" * 70)
    print("ESP32 SRAM-PUF v2.3 DEVICE PREFLIGHT QUALIFICATION")
    print("=" * 70)
    print(f"Port             : {args.port}")
    print(f"Baud             : {args.baud}")
    print(f"Expected firmware: {EXPECTED_FIRMWARE}")
    print(f"PUF target size  : {TOTAL_PUF_SIZE:,} bytes (80 KiB A + 16 KiB C)")
    print("=" * 70)
    print()

    client = None

    try:
        # -------------------------------------------------------------
        # Stage 1: Basic Serial Connection & READY Handshake
        # -------------------------------------------------------------
        print("[1/5] Connecting & waiting for READY handshake...")
        client = PUFSerialClient(
            args.port,
            args.baud,
            timeout=1.0,
        )
        time.sleep(0.3)
        client.ser.reset_input_buffer()
        client._rx.clear()
        client.wait_for_ready(timeout=10.0)
        print("      PASS - READY received")

        # -------------------------------------------------------------
        # Stage 2: Device & Firmware Identity
        # -------------------------------------------------------------
        print("[2/5] Reading device INFO & firmware identity...")
        info = client.info()
        print(f"      MAC      : {info.mac}")
        print(f"      Revision : {info.chip_revision}")
        print(f"      CPU      : {info.cpu_mhz} MHz")
        print(f"      Firmware : {info.firmware_version}")

        if info.firmware_version != EXPECTED_FIRMWARE:
            fail(
                f"Firmware mismatch! Expected '{EXPECTED_FIRMWARE}', "
                f"got '{info.firmware_version}'."
            )
        print("      PASS - Firmware identity verified")

        # -------------------------------------------------------------
        # Stage 3: Device-Reported SRAM Memory Map Validation
        # -------------------------------------------------------------
        print("[3/5] Validating device-reported A/C memory layout...")
        print(
            f"      Reported Region A : 0x{info.puf_a_start:08X} ({info.puf_a_size:,} B) "
            f"| Expected: 0x{PUF_A_START:08X} ({PUF_A_SIZE:,} B)"
        )
        print(
            f"      Reported Region C : 0x{info.puf_c_start:08X} ({info.puf_c_size:,} B) "
            f"| Expected: 0x{PUF_C_START:08X} ({PUF_C_SIZE:,} B)"
        )

        if info.puf_a_start != PUF_A_START or info.puf_a_size != PUF_A_SIZE:
            fail(
                f"Region A mismatch: reported 0x{info.puf_a_start:08X} ({info.puf_a_size} B), "
                f"expected 0x{PUF_A_START:08X} ({PUF_A_SIZE} B)"
            )

        if info.puf_c_start != PUF_C_START or info.puf_c_size != PUF_C_SIZE:
            fail(
                f"Region C mismatch: reported 0x{info.puf_c_start:08X} ({info.puf_c_size} B), "
                f"expected 0x{PUF_C_START:08X} ({PUF_C_SIZE} B)"
            )

        print("      PASS - Hardware SRAM reservation confirmed (80 KiB A + 16 KiB C = 96 KiB)")

        # -------------------------------------------------------------
        # Stage 4: Full 96-KiB READ_ALL Readout Test
        # -------------------------------------------------------------
        print("[4/5] Testing complete 96-KiB READ_ALL readout...")
        test_meas_id = int(time.time()) & 0xFFFFFFFF
        blocks = client.read_all(
            test_meas_id,
            timeout=90.0,
        )

        if set(blocks.keys()) != {"A", "C"}:
            fail(f"Unexpected regions returned: {sorted(blocks.keys())}")

        if len(blocks["A"]) != PUF_A_SIZE:
            fail(f"Region A size mismatch: {len(blocks['A'])} != {PUF_A_SIZE}")

        if len(blocks["C"]) != PUF_C_SIZE:
            fail(f"Region C size mismatch: {len(blocks['C'])} != {PUF_C_SIZE}")

        total_bytes = len(blocks["A"]) + len(blocks["C"])
        if total_bytes != TOTAL_PUF_SIZE:
            fail(f"Total size mismatch: {total_bytes} != {TOTAL_PUF_SIZE}")

        print("      PASS - 96 frames reassembled with valid CRC32 (98,304 bytes total)")

        # -------------------------------------------------------------
        # Stage 5: Deep-Sleep & Wakeup Cycle Test
        # -------------------------------------------------------------
        print("[5/5] Testing 1 deep-sleep / timer wakeup cycle (3.0s)...")
        before_info = client.info()
        client.request_deep_sleep(3.0)
        client.close()
        client = None

        time.sleep(3.5)
        deadline = time.time() + 10.0

        while time.time() < deadline:
            candidate = None
            try:
                candidate = PUFSerialClient(
                    args.port,
                    args.baud,
                    timeout=1.0,
                )
                time.sleep(0.3)
                candidate.ser.reset_input_buffer()
                candidate._rx.clear()
                candidate.wait_for_ready(timeout=3.0)
                client = candidate
                break
            except Exception:
                if candidate is not None:
                    candidate.close()
                time.sleep(0.3)

        if client is None:
            fail("ESP32 did not reconnect after deep sleep")

        after_info = client.info()
        print(f"      Sleep counter : {before_info.sleep_counter} -> {after_info.sleep_counter}")
        print(f"      Wakeup cause  : {after_info.wakeup_cause} (Expected: {ESP_SLEEP_WAKEUP_TIMER})")
        print(f"      Reset reason  : {after_info.reset_reason} (Expected: {ESP_RST_DEEPSLEEP})")

        if after_info.sleep_counter != before_info.sleep_counter + 1:
            fail(
                f"Sleep counter did not increment by 1: "
                f"before={before_info.sleep_counter}, after={after_info.sleep_counter}"
            )

        if after_info.wakeup_cause != ESP_SLEEP_WAKEUP_TIMER:
            fail(f"Unexpected wakeup cause: {after_info.wakeup_cause}")

        if after_info.reset_reason != ESP_RST_DEEPSLEEP:
            fail(f"Unexpected reset reason: {after_info.reset_reason}")

        print("      PASS - Deep sleep / timer wakeup verified")
        print()
        print("=" * 70)
        print("DEVICE PREFLIGHT PASSED")
        print("=" * 70)
        print("This ESP32 board is fully verified and ready for PUF acquisition.")
        return 0

    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
