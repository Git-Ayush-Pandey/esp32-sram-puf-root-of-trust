from __future__ import annotations

import argparse
import time
from pathlib import Path
import sys

SOFTWARE_ROOT = Path(__file__).resolve().parent.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.acquisition_common import (
    connect_ready,
    reconnect,
    save_reading,
    count_valid_readings,
    update_device_metadata,
)
from common.config import (
    DATA_ROOT,
    DEFAULT_BAUD,
    DEFAULT_PORT,
    MAX_DEVICES,
    MIN_WAIT_SECONDS,
    TOTAL_PUF_SIZE,
)
from protocol.device_registry import DeviceRegistry

ESP_RST_DEEPSLEEP = 8
ESP_SLEEP_WAKEUP_TIMER = 4
EXPECTED_FIRMWARE = "esp32_puf_acquisition_v2.3_96k"

DEFAULT_BATCH_SIZE = 50
DEFAULT_BATCH_REST_SECONDS = 120.0


def parse_args():
    parser = argparse.ArgumentParser(
        description="ESP32 SRAM-PUF Deep-Sleep Acquisition (v2.3 Standardized)"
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
    parser.add_argument(
        "--count",
        type=int,
        default=1000,
        help="Target total number of deep-sleep readings (default: 1000)",
    )
    parser.add_argument(
        "--wait",
        type=float,
        default=MIN_WAIT_SECONDS,
        help=f"Deep-sleep duration in seconds between readings (default: {MIN_WAIT_SECONDS:.1f})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Number of readings per batch before resting (default: {DEFAULT_BATCH_SIZE})",
    )
    parser.add_argument(
        "--batch-rest",
        type=float,
        default=DEFAULT_BATCH_REST_SECONDS,
        help=f"Rest duration in seconds after each batch (default: {DEFAULT_BATCH_REST_SECONDS:.0f})",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.count <= 0:
        raise SystemExit("--count must be greater than zero")
    if args.wait <= 0:
        raise SystemExit("--wait must be greater than zero")
    if args.batch_size <= 0:
        raise SystemExit("--batch-size must be greater than zero")
    if args.batch_rest < 0:
        raise SystemExit("--batch-rest must not be negative")

    DATA_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    registry = DeviceRegistry(
        DATA_ROOT / "device_registry.json",
        max_devices=MAX_DEVICES,
    )

    print("=" * 65)
    print("ESP32 SRAM-PUF - DEEP SLEEP ACQUISITION")
    print("=" * 65)
    print(f"Port              : {args.port}")
    print(f"Baud              : {args.baud}")
    print(f"Target readings   : {args.count}")
    print(f"Sleep interval    : {args.wait:.1f} s")
    print(f"Batching protocol : {args.batch_size} readings -> {args.batch_rest:.0f}s rest")
    print(f"Reading size      : {TOTAL_PUF_SIZE:,} bytes (80 KiB A + 16 KiB C)")
    print("=" * 65)
    print()

    client = connect_ready(
        args.port,
        args.baud,
    )

    try:
        info = client.info()

        if info.firmware_version != EXPECTED_FIRMWARE:
            raise RuntimeError(
                f"Unexpected firmware: '{info.firmware_version}'. "
                f"Expected '{EXPECTED_FIRMWARE}'."
            )

        device_id, is_new = registry.identify(
            info.mac
        )

        device_dir = DATA_ROOT / device_id
        condition_dir = device_dir / "deep_sleep"

        device_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        existing = count_valid_readings(
            condition_dir
        )

        print(f"Device            : {device_id}")
        print(f"eFuse MAC         : {info.mac}")
        print(f"Firmware          : {info.firmware_version}")
        print(
            f"Registry status   : "
            f"{'NEW' if is_new else 'EXISTING'}"
        )
        print(f"Existing readings : {existing} / {args.count}")
        print()

        update_device_metadata(
            device_dir,
            info,
        )

        previous_sleep_counter = info.sleep_counter
        acquired_this_run = 0

        while existing < args.count:
            index = existing + 1
            print(
                f"[{index}/{args.count}] "
                f"Entering deep sleep for {args.wait:.1f}s..."
            )

            try:
                client.request_deep_sleep(
                    args.wait
                )
            except Exception:
                pass

            client.close()

            client = reconnect(
                args.port,
                args.baud,
                args.wait,
            )

            info = client.info()
            print(
                f"  WAKE | "
                f"boot={info.boot_counter} "
                f"sleep={info.sleep_counter} "
                f"wake={info.wakeup_cause} "
                f"reset={info.reset_reason}"
            )

            if info.reset_reason != ESP_RST_DEEPSLEEP:
                raise RuntimeError(
                    "Deep-sleep verification failed: "
                    f"expected reset_reason={ESP_RST_DEEPSLEEP}, "
                    f"got {info.reset_reason}"
                )

            if info.wakeup_cause != ESP_SLEEP_WAKEUP_TIMER:
                raise RuntimeError(
                    "Deep-sleep verification failed: "
                    f"expected wakeup_cause={ESP_SLEEP_WAKEUP_TIMER}, "
                    f"got {info.wakeup_cause}"
                )

            if info.sleep_counter != previous_sleep_counter + 1:
                raise RuntimeError(
                    "Deep-sleep counter did not increment: "
                    f"expected {previous_sleep_counter + 1}, "
                    f"got {info.sleep_counter}"
                )

            previous_sleep_counter = info.sleep_counter

            print(
                f"  Reading {TOTAL_PUF_SIZE:,} bytes...",
                end="",
                flush=True,
            )

            reading_name = save_reading(
                client,
                condition_dir,
                "deep_sleep",
                device_id,
                info,
            )

            existing = count_valid_readings(
                condition_dir
            )
            acquired_this_run += 1

            update_device_metadata(
                device_dir,
                info,
            )

            print(
                f" OK -> deep_sleep/{reading_name}"
            )

            # Check batch pause condition based on session progress
            if existing < args.count and (acquired_this_run % args.batch_size == 0) and args.batch_rest > 0:
                print()
                print("-" * 65)
                print(f"  [PAUSE] Batch of {args.batch_size} readings complete in this session (Total: {existing}/{args.count}).")
                print(f"  Resting for {args.batch_rest:.0f} seconds to standardize operating duty cycle...")
                print("-" * 65)
                time.sleep(args.batch_rest)
                print()

        print()
        print("=" * 65)
        print("DEEP-SLEEP ACQUISITION COMPLETE")
        print("=" * 65)
        print(
            f"Total deep_sleep readings for {device_id}: "
            f"{existing}"
        )
        return 0

    except KeyboardInterrupt:
        print("\nAcquisition interrupted by user.")
        return 130
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
