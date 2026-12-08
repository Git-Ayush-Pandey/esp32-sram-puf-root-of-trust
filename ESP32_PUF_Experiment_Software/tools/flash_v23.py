r"""
flash_v23.py — Precompiled ESP32 SRAM-PUF v2.3 Immutable Firmware Flasher
========================================================================
Uploads the FROZEN, PRECOMPILED v2.3 production acquisition firmware binaries
from 'firmware_reference/approved_v23/' to a connected ESP32 board.

Validates SHA-256 hashes against 'sha256sums.txt' before flashing to ensure
100% cryptographic immutability and bit-level reproducibility across all 10 boards.

Usage (from ESP32_PUF_Experiment_Software directory):
    python tools/flash_v23.py [--port COM3]
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
FIRMWARE_DIR = SOFTWARE_ROOT / "firmware_reference" / "approved_v23"
BIN_FILE = FIRMWARE_DIR / "puf_acquisition_sketch.ino.bin"
CHECKSUM_FILE = FIRMWARE_DIR / "sha256sums.txt"
FQBN = "esp32:esp32:esp32"


def find_arduino_cli() -> Path | None:
    """Find arduino-cli executable dynamically."""
    user_home = Path.home()
    prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    prog_files_x86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    local_app = Path(os.environ.get("LOCALAPPDATA", str(user_home / "AppData" / "Local")))

    candidates = [
        local_app / "Programs" / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        local_app / "Arduino15" / "bin" / "arduino-cli.exe",
        prog_files / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        prog_files_x86 / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        user_home / ".arduino15" / "bin" / "arduino-cli.exe",
    ]
    for c in candidates:
        if c.exists():
            return c

    which_cli = shutil.which("arduino-cli")
    if which_cli:
        return Path(which_cli)

    return None


def verify_sha256sums() -> bool:
    """Verify cryptographic SHA-256 hashes of approved binary artifacts."""
    if not CHECKSUM_FILE.exists():
        print(f"[ERROR] SHA-256 manifest missing: {CHECKSUM_FILE}")
        return False

    all_match = True
    print("[1/2] Verifying SHA-256 cryptographic hashes of frozen binaries...")

    for line in CHECKSUM_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            continue

        expected_hash, filename = parts[0], parts[1].strip()
        target_file = FIRMWARE_DIR / filename

        if not target_file.exists():
            print(f"      [FAIL] Missing artifact: {filename}")
            all_match = False
            continue

        actual_hash = hashlib.sha256(target_file.read_bytes()).hexdigest()
        if actual_hash.lower() == expected_hash.lower():
            print(f"      [PASS] {filename} (SHA-256 verified)")
        else:
            print(f"      [FAIL] {filename} HASH MISMATCH!")
            print(f"             Expected : {expected_hash}")
            print(f"             Actual   : {actual_hash}")
            all_match = False

    return all_match


def parse_args():
    parser = argparse.ArgumentParser(
        description="Flash frozen pre-compiled v2.3 PUF firmware to an ESP32 device."
    )
    parser.add_argument(
        "--port",
        default="COM3",
        help="Serial COM port of target ESP32 (default: COM3)",
    )
    parser.add_argument(
        "--fqbn",
        default=FQBN,
        help=f"Fully Qualified Board Name (default: {FQBN})",
    )
    parser.add_argument(
        "--skip-hash-check",
        action="store_true",
        help="Skip SHA-256 integrity verification (not recommended)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    print("=" * 70)
    print("ESP32 SRAM-PUF v2.3 PRECOMPILED FIRMWARE FLASHER")
    print("=" * 70)
    print(f"Firmware Dir : {FIRMWARE_DIR}")
    print(f"Target Port  : {args.port}")
    print(f"Board FQBN   : {args.fqbn}")
    print("=" * 70)

    if not BIN_FILE.exists():
        print(f"[ERROR] Precompiled binary not found at: {BIN_FILE}")
        print("The approved frozen v2.3 binary package is missing.")
        return 1

    if not args.skip_hash_check:
        if not verify_sha256sums():
            print("\n[ERROR] SHA-256 integrity check failed. Flashing aborted.")
            return 1
        print("      PASS - All approved binaries cryptographically verified.\n")

    cli = find_arduino_cli()
    if not cli:
        print("[ERROR] arduino-cli executable could not be found.")
        print("Please ensure Arduino IDE 2.x or arduino-cli is installed.")
        return 1

    print("[2/2] Uploading PRECOMPILED v2.3 binaries (no compilation)...")
    print(f"      CLI: {cli}")

    # arduino-cli upload with --input-dir uploads the precompiled binary without recompiling
    cmd = [
        str(cli),
        "upload",
        "--fqbn", args.fqbn,
        "--port", args.port,
        "--input-dir", str(FIRMWARE_DIR),
    ]

    try:
        proc = subprocess.run(cmd, check=True)
        print()
        print("=" * 70)
        print("[PASS] FROZEN v2.3 FIRMWARE FLASHED SUCCESSFULLY")
        print("=" * 70)
        print("Next step: Run device preflight qualification:")
        print(f"    python -m acquisition.device_preflight --port {args.port}")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"\n[FAIL] Flashing failed with exit code {e.returncode}")
        return e.returncode
    except Exception as e:
        print(f"\n[FAIL] Flashing error: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
