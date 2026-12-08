from __future__ import annotations
import argparse
import sys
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
ESP_RST_SW = 3
EXPECTED_FIRMWARE = "esp32_puf_acquisition_v2.3_96k"
def parse_args():
    parser = argparse.ArgumentParser(
        description="ESP32 SRAM-PUF software-reset acquisition"
    )
    parser.add_argument(
        "--port",
        default=DEFAULT_PORT,
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=DEFAULT_BAUD,
    )
    parser.add_argument(
        "--count",
        type=int,
        default=5,
        help="Target total number of software-reset readings",
    )
    parser.add_argument(
        "--wait",
        type=float,
        default=MIN_WAIT_SECONDS,
        help="Wait time after reset before reconnecting",
    )
    return parser.parse_args()
def main() -> int:
    args = parse_args()
    if args.count <= 0:
        raise SystemExit("--count must be greater than zero")
    if args.wait < 0:
        raise SystemExit("--wait must not be negative")
    DATA_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )
    registry = DeviceRegistry(
        DATA_ROOT / "device_registry.json",
        max_devices=MAX_DEVICES,
    )
    print("=" * 65)
    print("ESP32 SRAM-PUF - SOFTWARE RESET ACQUISITION")
    print("=" * 65)
    print(f"Port              : {args.port}")
    print(f"Baud              : {args.baud}")
    print(f"Target readings   : {args.count}")
    print(f"Wait time         : {args.wait:.1f} s")
    print(f"Reading size      : {TOTAL_PUF_SIZE:,} bytes")
    print()
    client = connect_ready(
        args.port,
        args.baud,
    )
    try:
        info = client.info()
        if info.firmware_version != EXPECTED_FIRMWARE:
            raise RuntimeError(
                f"Unexpected firmware: {info.firmware_version}"
            )
        device_id, is_new = registry.identify(
            info.mac
        )
        device_dir = DATA_ROOT / device_id
        condition_dir = device_dir / "software_reset"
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
        print(f"Existing readings : {existing}")
        print()
        update_device_metadata(
            device_dir,
            info,
        )
        while existing < args.count:
            index = existing + 1
            print(
                f"[{index}/{args.count}] "
                "Requesting software reset..."
            )
            try:
                client.request_reset()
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
                f"  READY | "
                f"boot={info.boot_counter} "
                f"reset_reason={info.reset_reason}"
            )
            if info.reset_reason != ESP_RST_SW:
                raise RuntimeError(
                    "Software reset verification failed: "
                    f"expected reset_reason={ESP_RST_SW}, "
                    f"got {info.reset_reason}"
                )
            print(
                f"  Reading {TOTAL_PUF_SIZE:,} bytes...",
                end="",
                flush=True,
            )
            reading_name = save_reading(
                client,
                condition_dir,
                "software_reset",
                device_id,
                info,
            )
            existing = count_valid_readings(
                condition_dir
            )
            update_device_metadata(
                device_dir,
                info,
            )
            print(
                f" OK -> software_reset/{reading_name}"
            )
        print()
        print("=" * 65)
        print("SOFTWARE RESET ACQUISITION COMPLETE")
        print("=" * 65)
        print(
            f"Total software_reset readings: "
            f"{existing}"
        )
        return 0
    except KeyboardInterrupt:
        print("\nAcquisition interrupted.")
        return 130
    finally:
        client.close()
if __name__ == "__main__":
    raise SystemExit(main())
