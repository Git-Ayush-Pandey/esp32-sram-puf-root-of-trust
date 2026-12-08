"""
ESP32 SRAM-PUF — Temperature Intra-Device Hamming Distance Analysis

Analyzes every unique pair of readings for one device at one temperature.
The number of readings is detected automatically from the dataset folder,
so the same script can be rerun after adding more readings.

Input:
    data_v2/device_02/temperature_15C/reading_XXXX/A.bin
    data_v2/device_02/temperature_15C/reading_XXXX/C.bin

Output:
    results/Temperature_Intra_Device_Hamming_Distance/
        device_02/temperature_15C/
            A_pairwise_hd.npy
            A_pairwise_hd.csv
            A_summary.json
            A_summary.md
            A_hd_distribution.png
            A_normalized_hd_distribution.png
            (same six outputs for region C)

This script does not modify or copy the raw input readings.
"""

from pathlib import Path
import csv
import json
import re
import time

import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION — change these for another device/temperature
# ============================================================

import argparse

parser = argparse.ArgumentParser(description='Intra-device temperature HD analysis')
parser.add_argument('--device', type=int, default=2, help='Device number (e.g., 2)')
parser.add_argument('--temp', type=str, default='deep_sleep', help='Temperature folder name, e.g., temperature_30C')
args = parser.parse_args()

DEVICE_NUM = args.device
TEMPERATURE_FOLDER = args.temp
TEMPERATURE_LABEL = args.temp.replace('_', ' ')


# Locate the project root whether this script is in:
#   BTP-3 Latest/analysis/
# or another nested project folder.
SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
_candidates = [SCRIPT_DIR, SOFTWARE_ROOT, SOFTWARE_ROOT.parent]
PROJECT_ROOT = next(
    (p for p in _candidates if (p / "data_v2").is_dir()),
    SOFTWARE_ROOT.parent,
)

DATA_DIR = (
    PROJECT_ROOT
    / "data_v2"
    / f"device_{DEVICE_NUM:02d}"
    / TEMPERATURE_FOLDER
)

RESULTS_ROOT = (
    SOFTWARE_ROOT
    / "results"
    / "Temperature_Intra_Device_Hamming_Distance"
    / f"device_{DEVICE_NUM:02d}"
    / TEMPERATURE_FOLDER
)

REGIONS = {
    "A": {
        "filename": "A.bin",
        "size_bytes": 80 * 1024,
        "size_bits": 80 * 1024 * 8,
    },
    "C": {
        "filename": "C.bin",
        "size_bytes": 16 * 1024,
        "size_bits": 16 * 1024 * 8,
    },
}

BIT_COUNTS = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


# ============================================================
# DATASET DISCOVERY AND LOADING
# ============================================================

def discover_readings():
    """Return sorted reading numbers and reject gaps or malformed folders."""
    pattern = re.compile(r"^reading_(\d{4,})$")
    numbers = []

    if not DATA_DIR.is_dir():
        raise FileNotFoundError(f"Temperature dataset folder not found:\n{DATA_DIR}")

    for folder in DATA_DIR.iterdir():
        if folder.is_dir():
            match = pattern.match(folder.name)
            if match:
                numbers.append(int(match.group(1)))

    numbers.sort()

    if not numbers:
        raise FileNotFoundError(f"No reading_XXXX folders found in:\n{DATA_DIR}")

    expected = list(range(1, numbers[-1] + 1))
    if numbers != expected:
        missing = sorted(set(expected) - set(numbers))
        raise ValueError(
            "Reading folders are not continuous from reading_0001. "
            f"Missing reading numbers: {missing[:20]}"
        )

    return numbers


def load_all_readings(reading_numbers, region):
    expected_size = REGIONS[region]["size_bytes"]
    data = np.empty((len(reading_numbers), expected_size), dtype=np.uint8)

    print(f"    Loading {len(reading_numbers)} PUF-{region} readings...")

    for index, reading_num in enumerate(reading_numbers):
        path = DATA_DIR / f"reading_{reading_num:04d}" / REGIONS[region]["filename"]

        if not path.is_file():
            raise FileNotFoundError(f"Missing file:\n{path}")

        raw = path.read_bytes()
        if len(raw) != expected_size:
            raise ValueError(
                f"Invalid file size:\n{path}\n"
                f"Expected: {expected_size} bytes\nActual: {len(raw)} bytes"
            )

        data[index] = np.frombuffer(raw, dtype=np.uint8)

    return data


# ============================================================
# HAMMING DISTANCE AND STATISTICS
# ============================================================

def calculate_all_pair_hd(readings):
    """Calculate each unique pair exactly once."""
    n = readings.shape[0]
    number_of_pairs = n * (n - 1) // 2

    print(f"    Calculating {number_of_pairs:,} pairwise distances...")

    hd_values = np.empty(number_of_pairs, dtype=np.uint32)
    position = 0

    for i in range(n - 1):
        xor_data = np.bitwise_xor(readings[i + 1:], readings[i])
        pair_hd = BIT_COUNTS[xor_data].sum(axis=1, dtype=np.uint32)

        count = len(pair_hd)
        hd_values[position:position + count] = pair_hd
        position += count

        if (i + 1) % 25 == 0 or i == n - 2:
            print(f"      Progress: {i + 1}/{n - 1} reference readings")

    if position != number_of_pairs:
        raise RuntimeError(
            f"Pair count mismatch: expected {number_of_pairs}, got {position}"
        )

    return hd_values


def calculate_statistics(hd_values, total_bits):
    values = hd_values.astype(np.float64)
    normalized = values / total_bits * 100.0

    return {
        "number_of_pairs": int(len(hd_values)),
        "mean_hd_bits": float(np.mean(values)),
        "median_hd_bits": float(np.median(values)),
        "std_hd_bits": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0,
        "min_hd_bits": int(np.min(hd_values)),
        "max_hd_bits": int(np.max(hd_values)),
        "p01_hd_bits": float(np.percentile(values, 1)),
        "p05_hd_bits": float(np.percentile(values, 5)),
        "p25_hd_bits": float(np.percentile(values, 25)),
        "p75_hd_bits": float(np.percentile(values, 75)),
        "p95_hd_bits": float(np.percentile(values, 95)),
        "p99_hd_bits": float(np.percentile(values, 99)),
        "mean_hd_percent": float(np.mean(normalized)),
        "median_hd_percent": float(np.median(normalized)),
        "std_hd_percent": float(np.std(normalized, ddof=1)) if len(normalized) > 1 else 0.0,
        "min_hd_percent": float(np.min(normalized)),
        "max_hd_percent": float(np.max(normalized)),
        "p01_hd_percent": float(np.percentile(normalized, 1)),
        "p05_hd_percent": float(np.percentile(normalized, 5)),
        "p25_hd_percent": float(np.percentile(normalized, 25)),
        "p75_hd_percent": float(np.percentile(normalized, 75)),
        "p95_hd_percent": float(np.percentile(normalized, 95)),
        "p99_hd_percent": float(np.percentile(normalized, 99)),
    }


# ============================================================
# OUTPUTS
# ============================================================

def save_pairwise_csv(path, hd_values, total_bits, reading_numbers):
    print("    Writing pairwise CSV...")
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "reading_1",
            "reading_2",
            "hamming_distance_bits",
            "hamming_distance_percent",
        ])

        index = 0
        for i in range(len(reading_numbers) - 1):
            for j in range(i + 1, len(reading_numbers)):
                hd = int(hd_values[index])
                writer.writerow([
                    reading_numbers[i],
                    reading_numbers[j],
                    hd,
                    f"{hd / total_bits * 100.0:.9f}",
                ])
                index += 1


def save_plots(output_dir, hd_values, region, total_bits):
    plt.figure(figsize=(10, 6))
    plt.hist(hd_values, bins=60)
    plt.xlabel("Hamming Distance (bits)")
    plt.ylabel("Number of reading pairs")
    plt.title(
        f"Device {DEVICE_NUM:02d} — {TEMPERATURE_LABEL} — "
        f"PUF-{region} Intra-Device Hamming Distance"
    )
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_dir / f"{region}_hd_distribution.png", dpi=200)
    plt.close()

    normalized = hd_values.astype(np.float64) / total_bits * 100.0
    plt.figure(figsize=(10, 6))
    plt.hist(normalized, bins=60)
    plt.xlabel("Normalized Hamming Distance (%)")
    plt.ylabel("Number of reading pairs")
    plt.title(
        f"Device {DEVICE_NUM:02d} — {TEMPERATURE_LABEL} — "
        f"PUF-{region} Normalized Intra-Device HD"
    )
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_dir / f"{region}_normalized_hd_distribution.png", dpi=200)
    plt.close()


def save_markdown(path, region, summary):
    lines = [
        f"# Device {DEVICE_NUM:02d} — {TEMPERATURE_LABEL} — PUF-{region}",
        "## Exhaustive Intra-Device Hamming Distance",
        "",
        "### Dataset",
        "",
        f"- Readings: {summary['num_readings']:,}",
        f"- Unique reading pairs: {summary['number_of_pairs']:,}",
        f"- Region size: {summary['region_size_bytes']:,} bytes",
        f"- Region size: {summary['region_size_bits']:,} bits",
        "",
        "### Hamming Distance",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Mean | {summary['mean_hd_bits']:.3f} bits |",
        f"| Median | {summary['median_hd_bits']:.3f} bits |",
        f"| Standard deviation | {summary['std_hd_bits']:.3f} bits |",
        f"| Minimum | {summary['min_hd_bits']:,} bits |",
        f"| Maximum | {summary['max_hd_bits']:,} bits |",
        f"| 1st percentile | {summary['p01_hd_bits']:.3f} bits |",
        f"| 5th percentile | {summary['p05_hd_bits']:.3f} bits |",
        f"| 25th percentile | {summary['p25_hd_bits']:.3f} bits |",
        f"| 75th percentile | {summary['p75_hd_bits']:.3f} bits |",
        f"| 95th percentile | {summary['p95_hd_bits']:.3f} bits |",
        f"| 99th percentile | {summary['p99_hd_bits']:.3f} bits |",
        "",
        "### Normalized Hamming Distance",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Mean | {summary['mean_hd_percent']:.9f}% |",
        f"| Median | {summary['median_hd_percent']:.9f}% |",
        f"| Standard deviation | {summary['std_hd_percent']:.9f}% |",
        f"| Minimum | {summary['min_hd_percent']:.9f}% |",
        f"| Maximum | {summary['max_hd_percent']:.9f}% |",
        f"| 1st percentile | {summary['p01_hd_percent']:.9f}% |",
        f"| 5th percentile | {summary['p05_hd_percent']:.9f}% |",
        f"| 25th percentile | {summary['p25_hd_percent']:.9f}% |",
        f"| 75th percentile | {summary['p75_hd_percent']:.9f}% |",
        f"| 95th percentile | {summary['p95_hd_percent']:.9f}% |",
        f"| 99th percentile | {summary['p99_hd_percent']:.9f}% |",
        "",
        "### Interpretation",
        "",
        "Every unique pair of repeated readings from the same physical ESP32 "
        "at this temperature was compared.",
        "",
        "A lower intra-device Hamming distance indicates greater repeatability "
        "and reliability of the SRAM-PUF response.",
        "",
        "This analysis measures reliability, not inter-device uniqueness.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def analyze_region(region, reading_numbers):
    start = time.perf_counter()
    print(f"\n  PUF-{region}")

    readings = load_all_readings(reading_numbers, region)
    hd_values = calculate_all_pair_hd(readings)

    expected_pairs = len(reading_numbers) * (len(reading_numbers) - 1) // 2
    if len(hd_values) != expected_pairs:
        raise RuntimeError(
            f"Pair count mismatch: expected {expected_pairs}, got {len(hd_values)}"
        )

    total_bits = REGIONS[region]["size_bits"]
    summary = calculate_statistics(hd_values, total_bits)
    summary.update({
        "device": f"device_{DEVICE_NUM:02d}",
        "temperature_folder": TEMPERATURE_FOLDER,
        "temperature_label": TEMPERATURE_LABEL,
        "region": region,
        "num_readings": len(reading_numbers),
        "region_size_bytes": REGIONS[region]["size_bytes"],
        "region_size_bits": total_bits,
        "analysis_method": "Exhaustive all-pairs comparison",
    })

    np.save(RESULTS_ROOT / f"{region}_pairwise_hd.npy", hd_values)
    save_pairwise_csv(
        RESULTS_ROOT / f"{region}_pairwise_hd.csv",
        hd_values,
        total_bits,
        reading_numbers,
    )

    elapsed = time.perf_counter() - start
    summary["analysis_time_seconds"] = float(elapsed)

    (RESULTS_ROOT / f"{region}_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    save_markdown(RESULTS_ROOT / f"{region}_summary.md", region, summary)
    save_plots(RESULTS_ROOT, hd_values, region, total_bits)

    print(f"    Pairs: {len(hd_values):,}")
    print(
        f"    Mean HD: {summary['mean_hd_bits']:.3f} bits "
        f"({summary['mean_hd_percent']:.6f}%)"
    )
    print(
        f"    Median HD: {summary['median_hd_bits']:.3f} bits "
        f"({summary['median_hd_percent']:.6f}%)"
    )
    print(f"    Time: {elapsed:.2f} seconds")

    return summary


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 72)
    print("ESP32 SRAM-PUF — TEMPERATURE INTRA-DEVICE HAMMING DISTANCE")
    print("=" * 72)
    print(f"Device       : {DEVICE_NUM:02d}")
    print(f"Temperature  : {TEMPERATURE_LABEL}")
    print(f"Data folder  : {DATA_DIR}")

    reading_numbers = discover_readings()
    n = len(reading_numbers)
    pairs = n * (n - 1) // 2

    print(f"Readings     : {n}")
    print(f"Pairs/region : {pairs:,}")
    print("Regions      : A + C")
    print(f"Results      : {RESULTS_ROOT}")
    print()

    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

    all_summaries = []
    for region in ("A", "C"):
        all_summaries.append(analyze_region(region, reading_numbers))

    report = {
        "analysis": "Temperature_Intra_Device_Hamming_Distance",
        "device": f"device_{DEVICE_NUM:02d}",
        "temperature_folder": TEMPERATURE_FOLDER,
        "temperature_label": TEMPERATURE_LABEL,
        "num_readings": n,
        "pairs_per_region": pairs,
        "regions": all_summaries,
    }

    (RESULTS_ROOT / "temperature_analysis_summary.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    report_lines = [
        f"# Device {DEVICE_NUM:02d} — {TEMPERATURE_LABEL}",
        "## Temperature Intra-Device Hamming Distance Summary",
        "",
        f"- Readings: {n:,}",
        f"- Unique pairs per region: {pairs:,}",
        "",
        "| Region | Mean HD (%) | Median HD (%) | Std. dev. (%) |",
        "|---|---:|---:|---:|",
    ]
    for item in all_summaries:
        report_lines.append(
            f"| {item['region']} | {item['mean_hd_percent']:.9f} "
            f"| {item['median_hd_percent']:.9f} "
            f"| {item['std_hd_percent']:.9f} |"
        )
    report_lines.extend([
        "",
        "Each unique pair of readings from the same device at the stated "
        "temperature was compared. Lower intra-device HD indicates greater "
        "repeatability. This is a reliability analysis, not an inter-device "
        "uniqueness analysis.",
        "",
    ])
    (RESULTS_ROOT / "temperature_analysis_summary.md").write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )

    print("\n" + "=" * 72)
    print("TEMPERATURE ANALYSIS COMPLETE")
    print("=" * 72)
    print(f"Readings analyzed : {n}")
    print(f"Pairs per region  : {pairs:,}")
    print(f"Results saved to  : {RESULTS_ROOT}")


if __name__ == "__main__":
    main()
