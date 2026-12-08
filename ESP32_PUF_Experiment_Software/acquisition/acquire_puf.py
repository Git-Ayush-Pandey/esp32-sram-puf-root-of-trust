from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

# Allow: python software/acquisition/acquire_puf.py ...
SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.serial_client import PUFSerialClient, DeviceInfo
from common.config import (
    DATA_ROOT,
    PUF_A_START,
    PUF_A_SIZE,
    PUF_A_END,
    PUF_C_START,
    PUF_C_SIZE,
    PUF_C_END,
    TOTAL_PUF_SIZE,
)
from protocol.device_registry import DeviceRegistry


def atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
    tmp.replace(path)


def atomic_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")
    tmp.replace(path)


def validate_blocks(blocks: dict[str, bytes]) -> None:
    expected = {"A": PUF_A_SIZE, "C": PUF_C_SIZE}
    for region, size in expected.items():
        actual = len(blocks.get(region, b""))
        if actual != size:
            raise ValueError(f"{region}: {actual} bytes received, expected {size}")
    if sum(len(v) for v in blocks.values()) != TOTAL_PUF_SIZE:
        raise ValueError("total PUF payload length mismatch")


def get_existing_reading_numbers(device_dir: Path) -> list[int]:
    numbers = []
    if device_dir.exists():
        for p in device_dir.iterdir():
            if not p.is_dir():
                continue
            m = re.match(r"^reading_(\d+)$", p.name)
            if m:
                try:
                    numbers.append(int(m.group(1)))
                except ValueError:
                    pass
    return sorted(numbers)


def next_reading_number(device_dir: Path) -> int:
    numbers = get_existing_reading_numbers(device_dir)
    return max(numbers, default=0) + 1


def count_valid_readings(device_dir: Path) -> int:
    valid_count = 0
    if device_dir.exists():
        for p in device_dir.iterdir():
            if not p.is_dir() or not re.match(r"^reading_\d+$", p.name):
                continue
            a = p / "A.bin"
            c = p / "C.bin"
            if a.exists() and c.exists():
                if (
                    a.stat().st_size == PUF_A_SIZE
                    and c.stat().st_size == PUF_C_SIZE
                ):
                    valid_count += 1
    return valid_count


def update_device_metadata(
    device_dir: Path,
    info: DeviceInfo,
    device_id: str,
    first_seen_unix: float | None = None,
) -> None:
    readings_count = count_valid_readings(device_dir)
    total_bytes = readings_count * TOTAL_PUF_SIZE

    meta_path = device_dir / "metadata.json"
    if first_seen_unix is None:
        if meta_path.exists():
            try:
                with meta_path.open("r", encoding="utf-8") as f:
                    existing = json.load(f)
                first_seen_unix = existing.get("first_seen_unix")
            except Exception:
                pass
        if first_seen_unix is None:
            first_seen_unix = time.time()

    metadata = {
        "chip_model": "ESP32-D0WDQ6",
        "chip_revision": info.chip_revision,
        "cpu_mhz": info.cpu_mhz,
        "device_id": device_id,
        "efuse_mac": info.mac,
        "firmware": info.firmware_version,
        "first_seen_unix": first_seen_unix,
        "last_updated_unix": time.time(),
        "readings_count": readings_count,
        "regions": {
            "A": {
                "start": f"0x{PUF_A_START:08X}",
                "end": f"0x{PUF_A_END:08X}",
                "size_bytes": PUF_A_SIZE,
            },
            "C": {
                "start": f"0x{PUF_C_START:08X}",
                "end": f"0x{PUF_C_END:08X}",
                "size_bytes": PUF_C_SIZE,
            },
        },
        "synthetic": False,
        "total_bytes": total_bytes,
        "verified": true if False else True,
    }
    atomic_json(meta_path, metadata)


def parse_args():
    p = argparse.ArgumentParser(description="Real ESP32 SRAM-PUF physical acquisition")
    p.add_argument("--port", required=True, help="Serial COM port (e.g. COM3)")
    p.add_argument("--baud", type=int, default=115200, help="Baud rate (default 115200)")
    p.add_argument(
        "--device",
        default=None,
        help="Optional explicit device_XX assignment (verified against eFuse MAC registry).",
    )
    p.add_argument("--count", type=int, default=1, help="Number of readings to acquire (default: 1)")
    p.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delay in seconds between consecutive readings (default: 0.2)",
    )
    p.add_argument(
        "--max-devices",
        type=int,
        default=10,
        help="Maximum supported device count in registry (default: 10)",
    )
    return p.parse_args()


def connect_ready(port: str, baud: int) -> PUFSerialClient:
    client = PUFSerialClient(port, baud)
    try:
        time.sleep(0.5)
        client.ser.reset_input_buffer()
        client._rx.clear()
        client.wait_for_ready(timeout=10)
        return client
    except Exception:
        client.close()
        raise


def main():
    args = parse_args()
    if args.count <= 0:
        raise SystemExit("--count must be > 0")

    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    registry = DeviceRegistry(DATA_ROOT / "device_registry.json", max_devices=args.max_devices)

    client = connect_ready(args.port, args.baud)

    try:
        info = client.info()
        device_id, is_new = registry.identify(info.mac, args.device)

        device_dir = DATA_ROOT / device_id
        device_dir.mkdir(parents=True, exist_ok=True)

        status_str = "NEW DEVICE DISCOVERED & REGISTERED" if is_new else "EXISTING REGISTERED DEVICE"
        print(f"Status          : {status_str}")
        print(f"Physical device : {device_id}")
        print(f"eFuse MAC       : {info.mac}")
        print(f"Chip model      : ESP32-D0WDQ6 (revision {info.chip_revision})")
        print(f"CPU             : {info.cpu_mhz} MHz")
        print(f"Boot counter    : {info.boot_counter}")
        print(f"Firmware        : {info.firmware_version}")
        print(f"Target count    : {args.count}")
        print(f"Storage path    : {device_dir}")
        print("-" * 60)

        # Initialize/sync device metadata.json
        update_device_metadata(device_dir, info, device_id)

        successful_in_session = 0

        for i in range(args.count):
            reading_num = next_reading_number(device_dir)
            reading_name = f"reading_{reading_num:02d}"
            final_dir = device_dir / reading_name
            temp_dir = device_dir / f".{reading_name}.tmp"

            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
            temp_dir.mkdir(parents=True, exist_ok=True)

            measurement_id = int(time.time_ns() // 1_000_000) & 0xFFFFFFFF

            try:
                print(f"[{i + 1}/{args.count}] Acquiring {reading_name} (98,304 bytes)...",
                    end="",
                    flush=True,
                )

                blocks = client.read_all(measurement_id)
                validate_blocks(blocks)

                atomic_write(temp_dir / "A.bin", blocks["A"])
                atomic_write(temp_dir / "C.bin", blocks["C"])

                # Atomically commit reading directory
                temp_dir.replace(final_dir)

                # Update device-level metadata.json
                update_device_metadata(device_dir, info, device_id)

                successful_in_session += 1
                total_valid = count_valid_readings(device_dir)
                print(f" [OK] -> committed to {reading_name} (Total: {total_valid} readings)")

            except Exception as e:
                shutil.rmtree(temp_dir, ignore_errors=True)
                print(f" [FAILED: {e}]")
                raise

            if i + 1 < args.count and args.delay > 0:
                time.sleep(args.delay)

        print("-" * 60)
        final_total = count_valid_readings(device_dir)
        print(f"Acquisition complete: {successful_in_session} reading(s) saved in this session.")
        print(f"Total verified physical readings in {device_id}: {final_total}")
        return 0

    except KeyboardInterrupt:
        print("\nAcquisition interrupted by user. Existing committed readings are preserved.")
        return 130
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())



