# ----------------------------------------------------------------------
# find_optimal_8kb_window.py
# ----------------------------------------------------------------------
"""
Find the contiguous 4-byte word-aligned 8 KiB (65,536-bit) block with the
most 100%-stable SRAM cells, select 2 KiB (16,384 bits) from within it,
and export exact physical ESP32 SRAM addresses for presentation and firmware.

Usage:
    python -m ESP32_PUF_Experiment_Software.analysis.find_optimal_8kb_window [A|C]
If no argument is given, region "A" (PUF-A) is used.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd

# ---------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------
SOFTWARE_ROOT = pathlib.Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "Device02_Temperature_PUF_Analysis"

REGION_BASE_ADDRS = {
    "A": 0x3FFC71F8,
    "C": 0x3FFB9A20,
}

# Strict 100.00% stability across all pooled readings (0 flips in 3,500 cycles)
THRESHOLD = 1.0

# Contiguous window size: 8 KiB = 8,192 bytes = 65,536 bits (4-byte word aligned)
WINDOW_BYTES = 8 * 1024
WINDOW_BITS = WINDOW_BYTES * 8
ALIGNMENT_BITS = 32  # 4-byte word alignment for ESP32 SRAM reads

# Final PUF key/mask size: 2 KiB = 2,048 bytes = 16,384 bits
PUF_BYTES = 2 * 1024
PUF_BITS = PUF_BYTES * 8


def results_dir_for_device(device: str) -> pathlib.Path:
    if device == "device_02":
        return SOFTWARE_ROOT / "results" / "Device02_Temperature_PUF_Analysis"
    return SOFTWARE_ROOT / "results" / f"{device}_Temperature_PUF_Analysis"


def load_metrics(region: str, results_root: pathlib.Path = RESULTS_ROOT) -> pd.DataFrame:
    """Load per-bit stability CSV for the given region (A or C)."""
    csv_path = results_root / f"PUF_{region}" / "per_bit_metrics.csv"
    if not csv_path.is_file():
        raise FileNotFoundError(f"Metrics CSV not found: {csv_path}")
    return pd.read_csv(csv_path)


def stable_mask(df: pd.DataFrame) -> np.ndarray:
    """Boolean mask where pooled stability >= THRESHOLD."""
    return df["stability_pooled"].to_numpy() >= THRESHOLD


def slide_window(mask: np.ndarray) -> tuple[int, int]:
    """Return (best_start_bit, max_stable_bits) for a 4-byte-aligned 8 KiB window."""
    total_bits = mask.size
    if WINDOW_BITS > total_bits:
        raise ValueError("Window larger than the region size")

    csum = np.concatenate(([0], np.cumsum(mask.astype(np.int64))))
    window_counts = csum[WINDOW_BITS:] - csum[:-WINDOW_BITS]

    # Restrict candidates to 32-bit (4-byte) word boundaries
    aligned_counts = window_counts[::ALIGNMENT_BITS]
    best_aligned_idx = int(np.argmax(aligned_counts))
    best_start = best_aligned_idx * ALIGNMENT_BITS
    max_bits = int(aligned_counts[best_aligned_idx])
    return best_start, max_bits


def select_top_puf_bits(df: pd.DataFrame, start_bit: int) -> pd.DataFrame:
    """Select PUF_BITS (16,384) most-stable bits inside the chosen 8 KiB window."""
    window_df = df.iloc[start_bit : start_bit + WINDOW_BITS]
    sorted_win = window_df.sort_values(
        ["stability_pooled", "bit_index"], ascending=[False, True]
    )
    selected = sorted_win.head(PUF_BITS).sort_values("bit_index")
    if (selected["stability_pooled"] < THRESHOLD).any():
        raise RuntimeError(
            f"Fewer than {PUF_BITS} bits in the 8 KiB window meet stability >= {THRESHOLD}."
        )
    return selected.reset_index(drop=True)


def build_address_table(
    selected: pd.DataFrame, base_addr: int, window_start_bit: int
) -> pd.DataFrame:
    """Map selected global bit indices (MSB-first within each byte) to physical SRAM addresses."""
    bit_idx = selected["bit_index"].to_numpy(dtype=np.int64)
    byte_off_region = bit_idx // 8
    window_start_byte = window_start_bit // 8
    byte_off_window = byte_off_region - window_start_byte
    # device02_temperature_stable_bits.py uses np.unpackbits (MSB=bit 7 first -> idx % 8 == 0 is bit 7)
    bit_in_byte_msb0 = bit_idx % 8
    bit_pos_lsb0 = 7 - bit_in_byte_msb0
    phys_addrs = base_addr + byte_off_region

    return pd.DataFrame(
        {
            "puf_bit_idx": np.arange(len(bit_idx), dtype=np.int64),
            "global_bit_index": bit_idx,
            "sram_hex_address": [f"0x{a:08X}" for a in phys_addrs],
            "byte_offset_in_region": byte_off_region,
            "byte_offset_in_8kb_window": byte_off_window,
            "bit_pos_in_byte_lsb0": bit_pos_lsb0,
            "bit_mask_hex": [f"0x{(1 << b):02X}" for b in bit_pos_lsb0],
            "majority_value": selected["majority_value"].to_numpy(dtype=np.int64),
            "stability_pooled": selected["stability_pooled"].to_numpy(dtype=np.float64),
        }
    )


def write_c_mask_header(
    out_path: pathlib.Path,
    region: str,
    window_start_addr: int,
    window_end_addr: int,
    addr_df: pd.DataFrame,
) -> None:
    """Write a public 8 KiB bitmask C header selecting the 2 KiB PUF bits (no secrets stored)."""
    mask_bytes = np.zeros(WINDOW_BYTES, dtype=np.uint8)
    for b_off, bit_pos in zip(
        addr_df["byte_offset_in_8kb_window"], addr_df["bit_pos_in_byte_lsb0"]
    ):
        mask_bytes[b_off] |= 1 << bit_pos

    if int(np.unpackbits(mask_bytes).sum()) != PUF_BITS:
        raise AssertionError("Header bitmask popcount mismatch")

    lines = [
        "/* Auto-generated by find_optimal_8kb_window.py — PUBLIC BITMASK ONLY (no SRAM secret) */",
        "#ifndef PUF_2KB_MASK_H",
        "#define PUF_2KB_MASK_H",
        "",
        "#include <stdint.h>",
        "",
        f'#define PUF_SOURCE_REGION        "PUF_{region}"',
        f"#define PUF_WINDOW_START_ADDR    0x{window_start_addr:08X}UL",
        f"#define PUF_WINDOW_END_ADDR      0x{window_end_addr:08X}UL",
        f"#define PUF_WINDOW_SIZE_BYTES    {WINDOW_BYTES}U",
        f"#define PUF_SELECTED_BITS        {PUF_BITS}U",
        f"#define PUF_SELECTED_BYTES       {PUF_BYTES}U",
        "",
        "/* Bit j (0=LSB .. 7=MSB) of PUF_2KB_WINDOW_MASK[i] == 1 selects that cell at PUF_WINDOW_START_ADDR + i */",
        f"static const uint8_t PUF_2KB_WINDOW_MASK[{WINDOW_BYTES}] = {{",
    ]
    for i in range(0, WINDOW_BYTES, 16):
        chunk = ", ".join(f"0x{b:02X}" for b in mask_bytes[i : i + 16])
        comma = "," if i + 16 < WINDOW_BYTES else ""
        lines.append(f"    {chunk}{comma}")
    lines.extend(["};", "", "#endif /* PUF_2KB_MASK_H */", ""])
    out_path.write_text("\n".join(lines), encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Find optimal 4-byte-aligned 8 KiB SRAM window and export 2 KiB PUF mask."
    )
    parser.add_argument(
        "region_pos",
        nargs="?",
        default=None,
        help="Optional positional region (A or C)",
    )
    parser.add_argument(
        "--region",
        default=None,
        choices=["A", "C", "a", "c"],
        help="Target SRAM region (default: A)",
    )
    parser.add_argument(
        "--device",
        default="device_02",
        help="Target device folder (default: device_02)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    region = (args.region or args.region_pos or "A").upper()
    if region not in REGION_BASE_ADDRS:
        print("Region must be 'A' or 'C'.")
        sys.exit(1)

    results_root = results_dir_for_device(args.device)
    base_addr = REGION_BASE_ADDRS[region]
    df = load_metrics(region, results_root)
    mask = stable_mask(df)
    best_start, max_stable = slide_window(mask)
    selected = select_top_puf_bits(df, best_start)
    addr_df = build_address_table(selected, base_addr, best_start)

    window_start_byte = best_start // 8
    window_start_addr = base_addr + window_start_byte
    window_end_addr = window_start_addr + WINDOW_BYTES

    region_dir = results_root / f"PUF_{region}"
    region_dir.mkdir(parents=True, exist_ok=True)

    json_path = region_dir / "optimal_8kb_window.json"
    csv_path = region_dir / "puf_2kb_selected_addresses.csv"
    header_path = region_dir / "puf_2kb_mask.h"

    out = {
        "region": region,
        "region_base_addr": f"0x{base_addr:08X}",
        "threshold": THRESHOLD,
        "window_bytes": WINDOW_BYTES,
        "window_bits": WINDOW_BITS,
        "window_start_bit": best_start,
        "window_end_bit": best_start + WINDOW_BITS - 1,
        "window_start_addr": f"0x{window_start_addr:08X}",
        "window_end_addr_exclusive": f"0x{window_end_addr:08X}",
        "stable_bits_in_window": max_stable,
        "stable_bytes_equivalent_in_window": round(max_stable / 8.0, 3),
        "total_bits_in_region": int(mask.size),
        "stable_fraction_in_window": max_stable / WINDOW_BITS,
        "puf_size_bytes": PUF_BYTES,
        "puf_size_bits": PUF_BITS,
        "selected_majority_one_fraction": float(addr_df["majority_value"].mean()),
        "selected_addr_span_start": str(addr_df["sram_hex_address"].iloc[0]),
        "selected_addr_span_end": str(addr_df["sram_hex_address"].iloc[-1]),
        "address_csv_file": str(csv_path),
        "c_mask_header_file": str(header_path),
        "selected_puf_bits": addr_df["global_bit_index"].tolist(),
    }

    json_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    addr_df.to_csv(csv_path, index=False)
    write_c_mask_header(header_path, region, window_start_addr, window_end_addr, addr_df)

    print(f"--- Optimal 8 KiB window for PUF-{region} (100% stable) ---")
    print(f"Window SRAM range     : 0x{window_start_addr:08X} - 0x{window_end_addr:08X} (8,192 B)")
    print(f"Bit index range       : {best_start} - {best_start + WINDOW_BITS - 1}")
    print(
        f"100%-stable bits      : {max_stable:,} / {WINDOW_BITS:,} "
        f"({max_stable / WINDOW_BITS:.2%}, ~{max_stable / 8 / 1024:.2f} KiB)"
    )
    print(
        f"Selected 2 KiB PUF    : {PUF_BITS:,} bits "
        f"(span {addr_df['sram_hex_address'].iloc[0]} - {addr_df['sram_hex_address'].iloc[-1]}, "
        f"P(1) = {addr_df['majority_value'].mean():.4%})"
    )
    print("JSON summary          :", json_path)
    print("Address CSV           :", csv_path)
    print("Firmware C mask header:", header_path)


if __name__ == "__main__":
    main()
