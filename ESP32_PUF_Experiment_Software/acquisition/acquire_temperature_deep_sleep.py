from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.acquisition_common import (
    atomic_json,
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

# Keep the same batching/duty-cycle defaults as acquire_deep_sleep.py.
DEFAULT_COUNT = 500
DEFAULT_BATCH_SIZE = 500
DEFAULT_BATCH_REST_SECONDS = 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "ESP32 SRAM-PUF temperature acquisition using the standard "
            "deep-sleep procedure."
        )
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
        default=DEFAULT_COUNT,
        help=f"Target readings at this temperature (default: {DEFAULT_COUNT})",
    )
    parser.add_argument(
        "--wait",
        type=float,
        default=1.0,
        help=(
            "Deep-sleep duration between readings "
            f"(default: {MIN_WAIT_SECONDS:.1f} seconds)"
        ),
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Readings per batch (default: {DEFAULT_BATCH_SIZE})",
    )
    parser.add_argument(
        "--batch-rest",
        type=float,
        default=DEFAULT_BATCH_REST_SECONDS,
        help=(
            "Rest after each completed batch in seconds "
            f"(default: {DEFAULT_BATCH_REST_SECONDS:.0f})"
        ),
    )
    return parser.parse_args()


def ask_temperature() -> float:
    while True:
        raw = input(
            "Enter the ESP32 temperature in Celsius (e.g. 25 or 25.5): "
        ).strip()
        try:
            temperature = float(raw)
            if not (-40.0 <= temperature <= 125.0):
                raise ValueError
            return temperature
        except ValueError:
            print("Please enter a valid temperature between -40 and 125 °C.")


def temperature_folder_name(temperature: float) -> str:
    # Windows-safe folder names: temperature_25C, temperature_25p5C, etc.
    value = f"{temperature:g}".replace("-", "m").replace(".", "p")
    return f"temperature_{value}C"


def write_temperature_metadata(
    condition_dir: Path,
    temperature: float,
    target_count: int,
    device_id: str,
    mac: str,
) -> None:
    metadata = {
        "device_id": device_id,
        "efuse_mac": mac,
        "temperature_celsius": temperature,
        "acquisition_method": "deep_sleep",
        "target_readings": target_count,
        "valid_readings": count_valid_readings(condition_dir),
        "reading_size_bytes": TOTAL_PUF_SIZE,
        "last_updated_unix": time.time(),
    }
    atomic_json(condition_dir / "temperature_metadata.json", metadata)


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

    temperature = ask_temperature()
    condition_name = temperature_folder_name(temperature)

    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    registry = DeviceRegistry(
        DATA_ROOT / "device_registry.json",
        max_devices=MAX_DEVICES,
    )

    print("=" * 65)
    print("ESP32 SRAM-PUF - TEMPERATURE / DEEP-SLEEP ACQUISITION")
    print("=" * 65)
    print(f"Port              : {args.port}")
    print(f"Baud              : {args.baud}")
    print(f"Temperature       : {temperature:g} °C")
    print(f"Target readings   : {args.count}")
    print(f"Deep-sleep period : {args.wait:.1f} s")
    print(
        f"Batching protocol : {args.batch_size} readings -> "
        f"{args.batch_rest:.0f}s rest"
    )
    print(f"Reading size      : {TOTAL_PUF_SIZE:,} bytes (80 KiB A + 16 KiB C)")
    print("=" * 65)
    print()

    client = connect_ready(args.port, args.baud)

    try:
        info = client.info()
        if info.firmware_version != EXPECTED_FIRMWARE:
            raise RuntimeError(
                f"Unexpected firmware: '{info.firmware_version}'. "
                f"Expected '{EXPECTED_FIRMWARE}'."
            )

        device_id, is_new = registry.identify(info.mac)
        device_dir = DATA_ROOT / device_id
        condition_dir = device_dir / condition_name
        device_dir.mkdir(parents=True, exist_ok=True)
        condition_dir.mkdir(parents=True, exist_ok=True)

        existing = count_valid_readings(condition_dir)
        if existing > args.count:
            raise RuntimeError(
                f"This temperature folder already contains {existing} valid readings, "
                f"which is more than the requested target of {args.count}."
            )

        print(f"Device            : {device_id}")
        print(f"eFuse MAC         : {info.mac}")
        print(f"Firmware          : {info.firmware_version}")
        print(f"Registry status   : {'NEW' if is_new else 'EXISTING'}")
        print(f"Existing readings : {existing} / {args.count}")
        print(f"Output folder     : {condition_dir}")
        print()

        update_device_metadata(device_dir, info)
        write_temperature_metadata(
            condition_dir, temperature, args.count, device_id, info.mac
        )

        # This is the same deep-sleep verification sequence as
        # acquisition.acquire_deep_sleep; only the output directory differs.
        previous_sleep_counter = info.sleep_counter
        acquired_this_run = 0

        while existing < args.count:
            index = existing + 1
            print(
                f"[{index}/{args.count}] Entering deep sleep "
                f"for {args.wait:.1f}s..."
            )

            try:
                client.request_deep_sleep(args.wait)
            except Exception:
                # The board may disconnect immediately after accepting SLEEP.
                pass

            client.close()
            client = reconnect(args.port, args.baud, args.wait)

            info = client.info()
            print(
                f"  WAKE | boot={info.boot_counter} "
                f"sleep={info.sleep_counter} "
                f"wake={info.wakeup_cause} reset={info.reset_reason}"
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

            print(f"  Reading {TOTAL_PUF_SIZE:,} bytes...", end="", flush=True)
            reading_name = save_reading(
                client,
                condition_dir,
                f"deep_sleep_{condition_name}",
                device_id,
                info,
            )

            existing = count_valid_readings(condition_dir)
            acquired_this_run += 1
            write_temperature_metadata(
                condition_dir, temperature, args.count, device_id, info.mac
            )
            print(f" OK -> {condition_name}/{reading_name}")

            # Same batch pause policy as acquire_deep_sleep.py.
            if (
                existing < args.count
                and acquired_this_run % args.batch_size == 0
                and args.batch_rest > 0
            ):
                print()
                print("-" * 65)
                print(
                    f"  [PAUSE] Batch of {args.batch_size} readings complete "
                    f"(Total: {existing}/{args.count})."
                )
                print(
                    f"  Resting for {args.batch_rest:.0f} seconds "
                    "to standardize operating duty cycle..."
                )
                print("-" * 65)
                time.sleep(args.batch_rest)
                print()

        update_device_metadata(device_dir, info)
        write_temperature_metadata(
            condition_dir, temperature, args.count, device_id, info.mac
        )

        print()
        print("=" * 65)
        print("TEMPERATURE / DEEP-SLEEP ACQUISITION COMPLETE")
        print("=" * 65)
        print(f"Device            : {device_id}")
        print(f"Temperature       : {temperature:g} °C")
        print(f"New readings      : {acquired_this_run}")
        print(f"Total readings    : {existing}")
        print(f"Output folder     : {condition_dir}")
        return 0

    except KeyboardInterrupt:
        print("\nAcquisition interrupted. Completed readings have been preserved.")
        return 130
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
