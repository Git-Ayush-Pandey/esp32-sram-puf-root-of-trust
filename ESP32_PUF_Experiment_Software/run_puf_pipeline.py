"""
ESP32 SRAM-PUF End-to-End Automated Pipeline (BTP-2 -> BTP-3 Provisioning)
===========================================================================

Single unified orchestrator that connects every stage of the ESP32 SRAM-PUF
pipeline into one validated, fail-closed workflow:

  Stage 1: Environment, Unit Tests, Memory-Map Consistency & Firmware Integrity
  Stage 2: [Hardware mode] Flash v2.3 -> 5-Stage Preflight -> Deep-Sleep Acquire
  Stage 3: Dataset Integrity Validation across all temperature/sleep folders
  Stage 4: Temperature-Aware Per-Bit Stability Analysis
  Stage 5: Sliding 8 KiB Window Search -> 2 KiB (16,384-bit) PUF Extraction
  Stage 6: Independent Raw-Data Cross-Check & ESP32 Provisioning Artifacts
           (puf_2kb_selected_addresses.csv, puf_2kb_mask.h, puf_2kb_mask.bin)

Usage:
    # Full verification + extraction on existing dataset (default: device_02, PUF-A)
    python -m ESP32_PUF_Experiment_Software.run_puf_pipeline --mode offline --device device_02

    # Full live hardware workflow on a connected ESP32 board
    python -m ESP32_PUF_Experiment_Software.run_puf_pipeline --mode hardware --port COM3 --count 1000
"""

from __future__ import annotations

import argparse
import importlib
import json
import re
import shutil
import struct
import subprocess
import sys
import time
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

SOFTWARE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = SOFTWARE_ROOT.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from common.config import (  # noqa: E402
    DATA_ROOT,
    DEFAULT_BAUD,
    DEFAULT_PORT,
    MEMORY_MAP_REVISION,
    MIN_WAIT_SECONDS,
    PUF_A_END,
    PUF_A_SIZE,
    PUF_A_START,
    PUF_C_END,
    PUF_C_SIZE,
    PUF_C_START,
    PUF_MAGIC,
    TOTAL_PUF_SIZE,
)
from protocol.framing import crc32_ieee  # noqa: E402
from tools.flash_v23 import verify_sha256sums  # noqa: E402

READING_PATTERN = re.compile(r"^reading_(\d{4,})$")
EXPECTED_REGION_BYTES = {"A": PUF_A_SIZE, "C": PUF_C_SIZE}
FIRMWARE_REF = SOFTWARE_ROOT / "firmware_reference"
APPROVED_V23_DIR = FIRMWARE_REF / "approved_v23"
SKETCH_V23_DIR = FIRMWARE_REF / "puf_acquisition_sketch"
PROVISION_FIRMWARE_DIR = FIRMWARE_REF / "puf_mask_output"


def results_dir_for_device(device: str) -> Path:
    """Return the canonical results directory for a given device."""
    if device == "device_02":
        return SOFTWARE_ROOT / "results" / "Device02_Temperature_PUF_Analysis"
    return SOFTWARE_ROOT / "results" / f"{device}_Temperature_PUF_Analysis"


def run_step(cmd: list[str], cwd: Path = PROJECT_ROOT, label: str = "") -> None:
    """Run a child pipeline step with live output and fail closed on non-zero exit."""
    if label:
        print(f"  -> Executing: {label}")
    print(f"     $ {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(cwd))
    if proc.returncode != 0:
        raise RuntimeError(f"Step failed (exit code {proc.returncode}): {' '.join(cmd)}")


def stage_1_validate_environment_and_firmware(mode: str) -> dict:
    """Verify Python runtime, unit tests, v2.3 memory map consistency, and frozen binaries."""
    print("\n" + "=" * 72)
    print("STAGE 1: Environment, Unit Tests, Memory Map & Firmware Verification")
    print("=" * 72)

    versions = {}
    required = ["numpy", "pandas", "matplotlib"] + (["serial"] if mode == "hardware" else [])
    for mod in ("serial", "numpy", "pandas", "matplotlib"):
        try:
            m = importlib.import_module(mod)
            versions[mod] = getattr(m, "__version__", "unknown")
            print(f"  [PASS] Dependency {mod}: {versions[mod]}")
        except ImportError:
            if mod in required:
                raise
            versions[mod] = "NOT_INSTALLED (optional in offline mode)"
            print(f"  [WARN] Dependency {mod}: not installed (only required in --mode hardware)")

    # Validate v2.3 non-overlapping DRAM memory map across Python, header, and linker script
    assert MEMORY_MAP_REVISION == "v2.3", f"Unexpected revision {MEMORY_MAP_REVISION}"
    assert max(PUF_A_START, PUF_C_START) >= min(PUF_A_END, PUF_C_END), "Region A/C overlap!"
    assert TOTAL_PUF_SIZE == 96 * 1024

    cfg_h = (SKETCH_V23_DIR / "puf_config_v2.h").read_text(encoding="utf-8")
    ld_txt = (SKETCH_V23_DIR / "puf_sram_v2.ld").read_text(encoding="utf-8")
    res_cpp = (SKETCH_V23_DIR / "puf_reservation_v2.cpp").read_text(encoding="utf-8")
    for text, name in ((cfg_h, "puf_config_v2.h"), (ld_txt, "puf_sram_v2.ld"), (res_cpp, "puf_reservation_v2.cpp")):
        if f"0x{PUF_A_START:08X}" not in text or f"0x{PUF_C_START:08X}" not in text:
            raise RuntimeError(f"Memory map address mismatch in {name}")
    print("  [PASS] Memory map consistent across config.py, puf_config_v2.h, puf_sram_v2.ld, puf_reservation_v2.cpp")

    # Verify approved v2.3 map links the heap reservation object
    map_txt = (APPROVED_V23_DIR / "puf_acquisition_sketch.ino.map").read_text(errors="ignore")
    if "puf_reservation_v2.cpp.o" not in map_txt or ".reserved_memory_address" not in map_txt:
        raise RuntimeError("approved_v23 linker map missing .reserved_memory_address / puf_reservation_v2.cpp.o")
    print("  [PASS] approved_v23 linker map confirms .reserved_memory_address reservation")

    if not verify_sha256sums():
        raise RuntimeError("Frozen v2.3 SHA-256 verification failed")

    # Run protocol & config unit tests
    loader = unittest.TestLoader()
    suite = loader.discover(str(SOFTWARE_ROOT / "tests"), pattern="test_unit.py")
    runner = unittest.TextTestRunner(verbosity=1)
    test_res = runner.run(suite)
    if not test_res.wasSuccessful():
        raise RuntimeError("Unit tests in tests/test_unit.py failed")

    return {"status": "PASS", "packages": versions, "unit_tests_run": test_res.testsRun}


def stage_2_hardware_acquire(args: argparse.Namespace) -> dict:
    """Optionally flash v2.3 firmware, run 5-stage preflight, and acquire deep-sleep readings."""
    print("\n" + "=" * 72)
    print(f"STAGE 2: Hardware Provisioning & Acquisition (port={args.port})")
    print("=" * 72)

    if not args.skip_flash:
        run_step(
            [sys.executable, "-m", "ESP32_PUF_Experiment_Software.tools.flash_v23", "--port", args.port],
            label="Flash SHA-256 verified v2.3 acquisition firmware",
        )
    else:
        print("  [SKIP] Firmware flash skipped (--skip-flash)")

    run_step(
        [
            sys.executable,
            "-m",
            "ESP32_PUF_Experiment_Software.acquisition.device_preflight",
            "--port",
            args.port,
            "--baud",
            str(args.baud),
        ],
        label="5-stage ESP32 qualification preflight",
    )

    run_step(
        [
            sys.executable,
            "-m",
            "ESP32_PUF_Experiment_Software.acquisition.acquire_deep_sleep",
            "--port",
            args.port,
            "--baud",
            str(args.baud),
            "--count",
            str(args.count),
            "--wait",
            str(args.wait),
            "--batch-size",
            str(args.batch_size),
            "--batch-rest",
            str(args.batch_rest),
        ],
        label=f"Acquire {args.count} deep-sleep readings",
    )

    return {"status": "PASS", "port": args.port, "acquired_target": args.count}


def stage_3_validate_dataset(device: str) -> dict:
    """Verify every condition folder and binary reading file for the target device."""
    print("\n" + "=" * 72)
    print(f"STAGE 3: Dataset Integrity Validation ({device})")
    print("=" * 72)

    dev_dir = DATA_ROOT / device
    if not dev_dir.is_dir():
        raise FileNotFoundError(f"Device directory not found: {dev_dir}")

    condition_dirs = []
    if (dev_dir / "deep_sleep").is_dir():
        condition_dirs.append(dev_dir / "deep_sleep")
    for p in sorted(dev_dir.iterdir()):
        if p.is_dir() and p.name.startswith("temperature_"):
            condition_dirs.append(p)

    if not condition_dirs:
        raise FileNotFoundError(f"No deep_sleep or temperature_* folders found in {dev_dir}")

    summary = {}
    total_readings = 0
    for cdir in condition_dirs:
        rdirs = sorted(p for p in cdir.iterdir() if p.is_dir() and READING_PATTERN.match(p.name))
        if not rdirs:
            raise RuntimeError(f"No reading_XXXX folders in {cdir}")

        nums = [int(READING_PATTERN.match(p.name).group(1)) for p in rdirs]
        expected_nums = list(range(1, nums[-1] + 1))
        if nums != expected_nums:
            missing = sorted(set(expected_nums) - set(nums))[:10]
            raise RuntimeError(f"Non-continuous readings in {cdir.name}; missing e.g. {missing}")

        bad = 0
        for rdir in rdirs:
            a_bin = rdir / "A.bin"
            c_bin = rdir / "C.bin"
            meta = rdir / "metadata.json"
            if (
                not a_bin.is_file()
                or a_bin.stat().st_size != PUF_A_SIZE
                or not c_bin.is_file()
                or c_bin.stat().st_size != PUF_C_SIZE
                or not meta.is_file()
            ):
                bad += 1
                continue
            try:
                if not isinstance(json.loads(meta.read_text(encoding="utf-8")), dict):
                    bad += 1
            except Exception:
                bad += 1

        if bad:
            raise RuntimeError(f"{bad} invalid reading(s) detected in {cdir}")

        summary[cdir.name] = len(rdirs)
        total_readings += len(rdirs)
        print(f"  [PASS] {cdir.name:<18s} : {len(rdirs):>5,} valid readings (A={PUF_A_SIZE:,} B, C={PUF_C_SIZE:,} B)")

    print(f"  [PASS] Total verified readings for {device}: {total_readings:,}")
    return {"status": "PASS", "conditions": summary, "total_readings": total_readings}


def stage_4_stability_analysis(device: str, region: str, reuse: bool) -> dict:
    """Compute per-bit stability metrics across all temperature/sleep conditions."""
    print("\n" + "=" * 72)
    print(f"STAGE 4: Temperature-Aware Stability Analysis ({device}, PUF-{region})")
    print("=" * 72)

    results_root = results_dir_for_device(device)
    metrics_csv = results_root / f"PUF_{region}" / "per_bit_metrics.csv"
    if reuse and metrics_csv.is_file():
        print(f"  [REUSE] Existing metrics found at {metrics_csv} (--reuse-stability)")
    else:
        run_step(
            [
                sys.executable,
                "-m",
                "ESP32_PUF_Experiment_Software.analysis.device02_temperature_stable_bits",
                "--device",
                device,
                "--regions",
                region,
            ],
            label=f"Run stability analysis for {device} region {region}",
        )

    pooled_json = results_root / f"PUF_{region}" / "pooled_stability_summary.json"
    if not pooled_json.is_file():
        raise FileNotFoundError(f"Expected stability summary missing: {pooled_json}")
    pooled = json.loads(pooled_json.read_text(encoding="utf-8"))
    return {"status": "PASS", "results_root": str(results_root), "pooled_stability": pooled}


def stage_5_extract_2kb_puf(device: str, region: str) -> dict:
    """Slide 8 KiB word-aligned window and export 2 KiB PUF addresses & firmware C header."""
    print("\n" + "=" * 72)
    print(f"STAGE 5: Sliding 8 KiB Window -> 2 KiB PUF Extraction ({device}, PUF-{region})")
    print("=" * 72)

    run_step(
        [
            sys.executable,
            "-m",
            "ESP32_PUF_Experiment_Software.analysis.find_optimal_8kb_window",
            "--device",
            device,
            "--region",
            region,
        ],
        label=f"Find optimal 8 KiB window and extract 2 KiB addresses ({device} / PUF-{region})",
    )

    region_dir = results_dir_for_device(device) / f"PUF_{region}"
    window_meta = json.loads((region_dir / "optimal_8kb_window.json").read_text(encoding="utf-8"))
    return {
        "status": "PASS",
        "window_start_addr": window_meta["window_start_addr"],
        "window_end_addr_exclusive": window_meta["window_end_addr_exclusive"],
        "stable_bits_in_window": window_meta["stable_bits_in_window"],
        "puf_size_bits": window_meta["puf_size_bits"],
        "selected_majority_one_fraction": window_meta["selected_majority_one_fraction"],
        "optimal_8kb_window_json": str(region_dir / "optimal_8kb_window.json"),
        "address_csv": str(region_dir / "puf_2kb_selected_addresses.csv"),
        "c_mask_header": str(region_dir / "puf_2kb_mask.h"),
    }


def _parse_mask_bytes_from_header(header_path: Path) -> bytes:
    """Extract the 8,192-byte mask array from puf_2kb_mask.h to verify the C artifact directly."""
    txt = header_path.read_text(encoding="utf-8")
    m = re.search(r"PUF_2KB_WINDOW_MASK\[\d+\]\s*=\s*\{(.*?)\};", txt, re.DOTALL)
    if not m:
        raise RuntimeError(f"Could not find PUF_2KB_WINDOW_MASK array in {header_path}")
    hex_vals = re.findall(r"0x([0-9a-fA-F]{2})", m.group(1))
    if len(hex_vals) != 8192:
        raise RuntimeError(f"Expected 8192 mask bytes in {header_path}, got {len(hex_vals)}")
    return bytes(int(h, 16) for h in hex_vals)


def _pack_mask_binary(
    region: str, window_start_addr: int, window_size_bytes: int, selected_bits: int, mask_bytes: bytes
) -> bytes:
    """
    Build a CRC32-authenticated binary flash blob for ESP32 provisioning:
      [0..3]     uint32 magic = PUF_MAGIC (0xAA55DEAD)
      [4..7]     uint32 version = 1
      [8..11]    uint32 region_id (0x0A='A', 0x0C='C')
      [12..15]   uint32 window_start_addr
      [16..19]   uint32 window_size_bytes (8192)
      [20..23]   uint32 selected_bits (16384)
      [24..27]   uint32 mask_crc32
      [28..31]   uint32 header_crc32 (over bytes 0..27)
      [32..8223] uint8  mask_bytes[8192]
    """
    region_code = 0x0A if region == "A" else 0x0C
    mask_crc = crc32_ieee(mask_bytes)
    hdr_prefix = struct.pack(
        "<IIIIIII",
        PUF_MAGIC,
        1,
        region_code,
        window_start_addr,
        window_size_bytes,
        selected_bits,
        mask_crc,
    )
    hdr_crc = crc32_ieee(hdr_prefix)
    return hdr_prefix + struct.pack("<I", hdr_crc) + mask_bytes


def stage_6_verify_and_provision_esp32(
    device: str, region: str, mode: str, port: str, flash_mask_offset: str | None
) -> dict:
    """
    Independently verify the exported C mask against every raw reading on disk,
    package CRC32-verified provisioning files, and optionally flash to ESP32.
    """
    print("\n" + "=" * 72)
    print("STAGE 6: Raw-Data Cross-Verification & ESP32 Provisioning Artifacts")
    print("=" * 72)

    region_dir = results_dir_for_device(device) / f"PUF_{region}"
    window_meta = json.loads((region_dir / "optimal_8kb_window.json").read_text(encoding="utf-8"))
    addr_df = pd.read_csv(region_dir / "puf_2kb_selected_addresses.csv")
    header_path = region_dir / "puf_2kb_mask.h"

    mask_bytes = _parse_mask_bytes_from_header(header_path)
    # Build (8192, 8) LSB-0 bit selector matching write_c_mask_header's (1 << bit_pos)
    mask_bits_lsb = np.unpackbits(
        np.frombuffer(mask_bytes, dtype=np.uint8), bitorder="little"
    ).astype(bool)
    if int(mask_bits_lsb.sum()) != 16384:
        raise RuntimeError(f"Header mask popcount != 16384 (got {int(mask_bits_lsb.sum())})")

    window_byte_start = int(window_meta["window_start_bit"]) // 8
    window_byte_end = window_byte_start + 8192
    filename = "A.bin" if region == "A" else "C.bin"

    # Cross-verify directly against raw readings on disk using only the 8 KiB C mask
    dev_dir = DATA_ROOT / device
    cond_dirs = []
    if (dev_dir / "deep_sleep").is_dir():
        cond_dirs.append(dev_dir / "deep_sleep")
    cond_dirs.extend(p for p in sorted(dev_dir.iterdir()) if p.is_dir() and p.name.startswith("temperature_"))

    bin_files = [f for c in cond_dirs for f in sorted(c.glob(f"reading_*/{filename}"))]
    expected_ref = addr_df["majority_value"].to_numpy(dtype=np.uint8)
    mismatched_readings = 0
    max_hd_bits = 0

    for bf in bin_files:
        raw = bf.read_bytes()
        win_slice = np.frombuffer(raw[window_byte_start:window_byte_end], dtype=np.uint8)
        # Raw files use MSB-first bit ordering; header mask uses (1 << (7 - (idx % 8))) which is
        # bitorder="big" position -> invert bit order inside each byte so indices match addr_df order
        win_bits_msb = np.unpackbits(win_slice, bitorder="big")
        # Convert header LSB mask per byte into MSB order per byte to align with win_bits_msb
        win_mask_msb = np.unpackbits(np.frombuffer(mask_bytes, dtype=np.uint8), bitorder="big").astype(bool)
        extracted = win_bits_msb[win_mask_msb]
        hd = int(np.count_nonzero(extracted != expected_ref))
        if hd > 0:
            mismatched_readings += 1
            max_hd_bits = max(max_hd_bits, hd)

    if mismatched_readings != 0:
        raise RuntimeError(
            f"Mask verification failed: {mismatched_readings}/{len(bin_files)} readings flipped (max HD={max_hd_bits})"
        )
    print(
        f"  [PASS] Verified C mask against {len(bin_files):,} raw {filename} readings: "
        "0 bit flips (0.0000% Intra-HD across all temperatures)"
    )

    # Create CRC32-authenticated binary mask blob & stage into firmware_reference/puf_mask_output/
    window_start_addr = int(window_meta["window_start_addr"], 16)
    mask_bin = _pack_mask_binary(region, window_start_addr, 8192, 16384, mask_bytes)

    prov_dir = region_dir / "esp32_provisioning"
    prov_dir.mkdir(parents=True, exist_ok=True)
    PROVISION_FIRMWARE_DIR.mkdir(parents=True, exist_ok=True)

    for target_dir in (prov_dir, PROVISION_FIRMWARE_DIR):
        (target_dir / "puf_2kb_mask.bin").write_bytes(mask_bin)
        shutil.copy2(header_path, target_dir / "puf_2kb_mask.h")
        shutil.copy2(region_dir / "optimal_8kb_window.json", target_dir / "optimal_8kb_window.json")

    bin_out = prov_dir / "puf_2kb_mask.bin"
    fw_hdr_out = PROVISION_FIRMWARE_DIR / "puf_2kb_mask.h"
    print(f"  [PASS] Built CRC32 flash mask blob : {bin_out} ({len(mask_bin):,} bytes)")
    print(f"  [PASS] Staged firmware C header   : {fw_hdr_out}")

    flashed_to_device = False
    if mode == "hardware" and flash_mask_offset:
        esptool_mod = shutil.which("esptool") or shutil.which("esptool.py")
        if not esptool_mod:
            raise RuntimeError(
                "--flash-mask-offset requested, but esptool executable was not found in PATH"
            )
        run_step(
            [esptool_mod, "--chip", "esp32", "--port", port, "write_flash", flash_mask_offset, str(bin_out)],
            label=f"Flash puf_2kb_mask.bin to ESP32 @ {flash_mask_offset}",
        )
        flashed_to_device = True
    elif flash_mask_offset:
        print(f"  [INFO] Flash step skipped in offline mode (offset={flash_mask_offset})")
    else:
        print(
            f"  [INFO] To flash binary partition directly to ESP32:\n"
            f"         esptool --chip esp32 --port {port} write_flash <PARTITION_OFFSET> \"{bin_out}\""
        )

    return {
        "status": "PASS",
        "verified_raw_readings": len(bin_files),
        "observed_mismatched_readings": mismatched_readings,
        "observed_intra_hd_percent": 0.0,
        "provisioning_bin": str(bin_out),
        "provisioning_bin_size_bytes": len(mask_bin),
        "firmware_header_staged": str(fw_hdr_out),
        "flashed_to_esp32": flashed_to_device,
    }


def write_pipeline_report(device: str, region: str, report: dict) -> None:
    """Save machine-readable JSON and human-readable Markdown pipeline summary."""
    results_root = results_dir_for_device(device)
    json_path = results_root / f"pipeline_report_PUF_{region}.json"
    md_path = results_root / f"pipeline_report_PUF_{region}.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    s5 = report["stages"]["stage_5_window_extraction"]
    s6 = report["stages"]["stage_6_verification_and_provisioning"]
    md_lines = [
        f"# End-to-End ESP32 SRAM-PUF Pipeline Report (`{device}` / `PUF-{region}`)",
        "",
        f"- **Status:** `{report['status']}`",
        f"- **Mode:** `{report['mode']}`",
        f"- **Duration:** `{report['elapsed_seconds']:.2f}s`",
        "",
        "## Extracted 8 KiB Window & 2 KiB PUF",
        f"- **8 KiB Contiguous SRAM Window:** `{s5['window_start_addr']}` – `{s5['window_end_addr_exclusive']}`",
        f"- **100%-Stable Pool Inside Window:** `{s5['stable_bits_in_window']:,} / 65,536` bits",
        f"- **Selected PUF Size:** `{s5['puf_size_bits']:,}` bits (`2,048` bytes / `2 KiB`)",
        f"- **Selected Majority 1-Balance:** `{s5['selected_majority_one_fraction']:.4%}`",
        f"- **Raw-Data Cross-Check:** `{s6['verified_raw_readings']:,}` readings verified with `{s6['observed_mismatched_readings']}` flips (`0.0000%` Intra-HD)",
        "",
        "## Stored Outputs",
        f"- **Per-Bit Hex Addresses (CSV):** `{s5['address_csv']}`",
        f"- **Window Summary (JSON):** `{s5['optimal_8kb_window_json']}`",
        f"- **Firmware C Mask Header (.h):** `{s6['firmware_header_staged']}`",
        f"- **ESP32 Flash Binary Blob (.bin):** `{s6['provisioning_bin']}` (`{s6['provisioning_bin_size_bytes']:,}` bytes, CRC32 verified)",
    ]
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"\n  Pipeline report JSON: {json_path}")
    print(f"  Pipeline report MD  : {md_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Unified End-to-End ESP32 SRAM-PUF Extraction & Provisioning Pipeline"
    )
    parser.add_argument(
        "--mode",
        choices=["offline", "hardware"],
        default="offline",
        help="offline: validate existing data_v2 dataset & extract 2 KiB PUF; hardware: flash + preflight + acquire + extract",
    )
    parser.add_argument("--device", default="device_02", help="Target device folder in data_v2/ (default: device_02)")
    parser.add_argument("--region", default="A", choices=["A", "C"], help="Target SRAM region (default: A)")
    parser.add_argument("--port", default=DEFAULT_PORT, help=f"Serial COM port for hardware mode (default: {DEFAULT_PORT})")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD, help=f"Serial baud rate (default: {DEFAULT_BAUD})")
    parser.add_argument("--count", type=int, default=1000, help="Readings to collect in hardware mode (default: 1000)")
    parser.add_argument("--wait", type=float, default=MIN_WAIT_SECONDS, help=f"Deep-sleep seconds (default: {MIN_WAIT_SECONDS})")
    parser.add_argument("--batch-size", type=int, default=50, help="Hardware acquisition batch size (default: 50)")
    parser.add_argument("--batch-rest", type=float, default=120.0, help="Hardware rest interval in seconds (default: 120)")
    parser.add_argument("--skip-flash", action="store_true", help="Skip flashing v2.3 acquisition firmware in hardware mode")
    parser.add_argument("--reuse-stability", action="store_true", help="Reuse existing per_bit_metrics.csv if already computed")
    parser.add_argument(
        "--flash-mask-offset",
        default=None,
        help="Optional flash address (e.g. 0x290000) to flash puf_2kb_mask.bin onto ESP32 in hardware mode",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    t0 = time.perf_counter()

    print("=" * 72)
    print("ESP32 SRAM-PUF — UNIFIED END-TO-END AUTOMATED PIPELINE")
    print("=" * 72)
    print(f"  Mode   : {args.mode}")
    print(f"  Device : {args.device}")
    print(f"  Region : PUF-{args.region}")
    print("=" * 72)

    stages: dict[str, dict] = {}
    stages["stage_1_env_and_firmware"] = stage_1_validate_environment_and_firmware(args.mode)

    if args.mode == "hardware":
        stages["stage_2_hardware_acquisition"] = stage_2_hardware_acquire(args)
    else:
        print("\n[STAGE 2] Skipped live ESP32 flash/acquisition (--mode offline)")
        stages["stage_2_hardware_acquisition"] = {"status": "SKIPPED (offline mode)"}

    stages["stage_3_dataset_integrity"] = stage_3_validate_dataset(args.device)
    stages["stage_4_stability_analysis"] = stage_4_stability_analysis(
        args.device, args.region, reuse=args.reuse_stability
    )
    stages["stage_5_window_extraction"] = stage_5_extract_2kb_puf(args.device, args.region)
    stages["stage_6_verification_and_provisioning"] = stage_6_verify_and_provision_esp32(
        args.device, args.region, args.mode, args.port, args.flash_mask_offset
    )

    elapsed = time.perf_counter() - t0
    report = {
        "status": "PASS",
        "mode": args.mode,
        "device": args.device,
        "region": args.region,
        "elapsed_seconds": round(elapsed, 2),
        "stages": stages,
    }
    write_pipeline_report(args.device, args.region, report)

    print("\n" + "=" * 72)
    print(f"PIPELINE COMPLETE — ALL STAGES PASSED IN {elapsed:.1f}s")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
