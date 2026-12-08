"""
ESP32 SRAM-PUF — ANALYSIS 06
BIT BIAS / CROSS-DEVICE UNIFORMITY

Purpose:
    Analyze the distribution of each SRAM bit position across devices.

For each bit position:
    - Compute P(1) for each device using all 1000 readings.
    - Compute cross-device mean P(1).
    - Compute cross-device standard deviation.
    - Determine whether the bit is biased toward 0 or 1.
    - Determine how many devices have the bit as 1.
    - Identify bits that are identical across all devices.

PUF-A and PUF-C are analyzed independently.

Important:
    This analysis does NOT select final PUF bits.
    Stable-but-common bits must be distinguished from
    stable-and-device-discriminating bits.
"""

from pathlib import Path
import json
import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "06_Bit_Bias"

DEVICES = [f"device_{i:02d}" for i in range(1, 10)]

REGIONS = {
    "A": {
        "directory": "deep_sleep",
        "filename": "A.bin",
        "size_bytes": 81920,
    },
    "C": {
        "directory": "deep_sleep",
        "filename": "C.bin",
        "size_bytes": 16384,
    },
}

EXPECTED_READINGS = 1000


# ============================================================
# HELPERS
# ============================================================

def load_region(device: str, region: str) -> np.ndarray:
    """
    Load all readings for one device and region.

    Returns:
        uint8 array of shape:
            (1000, number_of_bytes)
    """

    cfg = REGIONS[region]

    root = DATA_ROOT / device / cfg["directory"]

    files = sorted(
        root.glob("reading_*/" + cfg["filename"])
    )

    if len(files) != EXPECTED_READINGS:
        raise RuntimeError(
            f"{device} PUF-{region}: expected "
            f"{EXPECTED_READINGS} readings, found {len(files)}"
        )

    data = []

    for path in files:
        raw = path.read_bytes()

        if len(raw) != cfg["size_bytes"]:
            raise RuntimeError(
                f"Invalid size: {path}\n"
                f"Expected: {cfg['size_bytes']}\n"
                f"Actual:   {len(raw)}"
            )

        data.append(np.frombuffer(raw, dtype=np.uint8))

    return np.stack(data, axis=0)


def bytes_to_bit_matrix(data: np.ndarray) -> np.ndarray:
    """
    Convert:

        (readings, bytes)

    into:

        (readings, bits)
    """

    return np.unpackbits(data, axis=1)


def safe_entropy(p: np.ndarray) -> np.ndarray:
    """
    Binary Shannon entropy for p=P(1).

        H(p) = -p log2(p) - (1-p) log2(1-p)

    Handles p=0 and p=1 safely.
    """

    p = np.asarray(p, dtype=np.float64)

    result = np.zeros_like(p)

    mask = (p > 0.0) & (p < 1.0)

    result[mask] = (
        -p[mask] * np.log2(p[mask])
        - (1.0 - p[mask]) * np.log2(1.0 - p[mask])
    )

    return result


def save_json(path: Path, obj: dict):
    path.write_text(
        json.dumps(obj, indent=2),
        encoding="utf-8"
    )


def save_text(path: Path, text: str):
    path.write_text(text, encoding="utf-8")


# ============================================================
# PER-REGION ANALYSIS
# ============================================================

def analyze_region(region: str):

    print()
    print("=" * 70)
    print(f"ANALYSIS 06 — PUF-{region} BIT BIAS")
    print("=" * 70)

    region_root = RESULTS_ROOT / "overall" / f"PUF_{region}"
    region_root.mkdir(parents=True, exist_ok=True)

    device_p1 = []

    # --------------------------------------------------------
    # Load every device
    # --------------------------------------------------------

    for device in DEVICES:

        print(f"    Loading {device} PUF-{region}...")

        data = load_region(device, region)

        bits = bytes_to_bit_matrix(data)

        # P(1) for every bit position within this device
        p1 = bits.mean(axis=0)

        device_p1.append(p1)

    device_p1 = np.stack(device_p1, axis=0)

    # Shape:
    #   (9 devices, number_of_bits)

    num_devices, num_bits = device_p1.shape

    # --------------------------------------------------------
    # Cross-device statistics
    # --------------------------------------------------------

    mean_p1 = device_p1.mean(axis=0)

    std_p1 = device_p1.std(axis=0)

    min_p1 = device_p1.min(axis=0)

    max_p1 = device_p1.max(axis=0)

    range_p1 = max_p1 - min_p1

    # Number of devices where this bit is mostly 1
    devices_majority_one = np.sum(device_p1 > 0.5, axis=0)

    # Number of devices where this bit is mostly 0
    devices_majority_zero = np.sum(device_p1 < 0.5, axis=0)

    # Bits exactly identical across all devices
    all_devices_same = (
        np.all(device_p1 == 0.0, axis=0)
        |
        np.all(device_p1 == 1.0, axis=0)
    )

    # --------------------------------------------------------
    # Bias
    # --------------------------------------------------------

    bias_from_half = np.abs(mean_p1 - 0.5)

    # Thresholds for population-level bias
    bias_01 = bias_from_half >= 0.01
    bias_05 = bias_from_half >= 0.05
    bias_10 = bias_from_half >= 0.10
    bias_20 = bias_from_half >= 0.20

    # --------------------------------------------------------
    # Entropy
    # --------------------------------------------------------

    entropy = safe_entropy(mean_p1)

    # --------------------------------------------------------
    # Per-bit table
    # --------------------------------------------------------

    table = pd.DataFrame({
        "bit_index": np.arange(num_bits),

        "mean_p1": mean_p1,
        "std_p1": std_p1,

        "min_p1": min_p1,
        "max_p1": max_p1,
        "range_p1": range_p1,

        "bias_from_0.5": bias_from_half,

        "devices_majority_0": devices_majority_zero,
        "devices_majority_1": devices_majority_one,

        "all_devices_same": all_devices_same,

        "shannon_entropy": entropy,
    })

    # Add individual device P(1)
    for i, device in enumerate(DEVICES):
        table[f"{device}_p1"] = device_p1[i]

    table_path = region_root / f"PUF_{region}_cross_device_bit_bias.csv"
    table.to_csv(table_path, index=False)

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    summary = {
        "region": region,
        "devices": DEVICES,
        "num_devices": int(num_devices),
        "num_bits": int(num_bits),
        "readings_per_device": EXPECTED_READINGS,

        "cross_device_mean_p1": {
            "mean": float(mean_p1.mean()),
            "median": float(np.median(mean_p1)),
            "std": float(mean_p1.std()),
            "min": float(mean_p1.min()),
            "max": float(mean_p1.max()),
        },

        "cross_device_std_p1": {
            "mean": float(std_p1.mean()),
            "median": float(np.median(std_p1)),
            "max": float(std_p1.max()),
        },

        "p1_distribution": {
            "bits_mean_p1_0_to_0.1": int(np.sum(mean_p1 < 0.1)),
            "bits_mean_p1_0.1_to_0.25": int(
                np.sum((mean_p1 >= 0.1) & (mean_p1 < 0.25))
            ),
            "bits_mean_p1_0.25_to_0.4": int(
                np.sum((mean_p1 >= 0.25) & (mean_p1 < 0.4))
            ),
            "bits_mean_p1_0.4_to_0.6": int(
                np.sum((mean_p1 >= 0.4) & (mean_p1 <= 0.6))
            ),
            "bits_mean_p1_0.6_to_0.75": int(
                np.sum((mean_p1 > 0.6) & (mean_p1 <= 0.75))
            ),
            "bits_mean_p1_0.75_to_0.9": int(
                np.sum((mean_p1 > 0.75) & (mean_p1 <= 0.9))
            ),
            "bits_mean_p1_0.9_to_1": int(np.sum(mean_p1 > 0.9)),
        },

        "bias_thresholds": {
            "abs_bias_ge_0.01": int(np.sum(bias_01)),
            "abs_bias_ge_0.05": int(np.sum(bias_05)),
            "abs_bias_ge_0.10": int(np.sum(bias_10)),
            "abs_bias_ge_0.20": int(np.sum(bias_20)),
        },

        "identical_across_all_devices": int(
            np.sum(all_devices_same)
        ),

        "high_cross_device_variation": {
            "std_p1_ge_0.10": int(np.sum(std_p1 >= 0.10)),
            "std_p1_ge_0.20": int(np.sum(std_p1 >= 0.20)),
            "range_p1_ge_0.50": int(np.sum(range_p1 >= 0.50)),
            "range_p1_ge_0.75": int(np.sum(range_p1 >= 0.75)),
        },

        "entropy": {
            "mean_shannon_entropy": float(entropy.mean()),
            "median_shannon_entropy": float(
                np.median(entropy)
            ),
            "bits_entropy_ge_0.99": int(
                np.sum(entropy >= 0.99)
            ),
            "bits_entropy_ge_0.95": int(
                np.sum(entropy >= 0.95)
            ),
            "bits_entropy_ge_0.90": int(
                np.sum(entropy >= 0.90)
            ),
        },
    }

    save_json(
        region_root / f"PUF_{region}_summary.json",
        summary
    )

    # --------------------------------------------------------
    # Markdown report
    # --------------------------------------------------------

    report = f"""# Analysis 06 — PUF-{region} Bit Bias / Cross-Device Uniformity

## Dataset

- Devices: {num_devices}
- Readings per device: {EXPECTED_READINGS:,}
- Total bit positions: {num_bits:,}

## Cross-device P(1)

Mean P(1):
**{mean_p1.mean():.6f}**

Median P(1):
**{np.median(mean_p1):.6f}**

Standard deviation of bit-wise mean P(1):
**{mean_p1.std():.6f}**

## Cross-device variation

Mean per-bit cross-device standard deviation:
**{std_p1.mean():.6f}**

Maximum:
**{std_p1.max():.6f}**

## Identical bits

Bits identical across all nine devices:
**{np.sum(all_devices_same):,}**

## Bias

Bits with |P(1) - 0.5| >= 0.01:
**{np.sum(bias_01):,}**

Bits with |P(1) - 0.5| >= 0.05:
**{np.sum(bias_05):,}**

Bits with |P(1) - 0.5| >= 0.10:
**{np.sum(bias_10):,}**

Bits with |P(1) - 0.5| >= 0.20:
**{np.sum(bias_20):,}**

## Entropy

Mean Shannon entropy:
**{entropy.mean():.6f} bits**

Median Shannon entropy:
**{np.median(entropy):.6f} bits**

Bits with entropy >= 0.99:
**{np.sum(entropy >= 0.99):,}**

Bits with entropy >= 0.95:
**{np.sum(entropy >= 0.95):,}**

Bits with entropy >= 0.90:
**{np.sum(entropy >= 0.90):,}**

## Interpretation

This analysis characterizes the behavior of the same bit positions
across the nine ESP32 devices.

High stability within a device does not guarantee uniqueness between
devices. Therefore, cross-device variation is examined independently.

The results should be interpreted together with:

- Analysis 05 — Bit Stability / Reliability
- Analysis 04 — Inter-Device Hamming Distance
- Analysis 08 — Stable-Bit Selection

No final PUF-bit selection is performed here.
"""

    save_text(
        region_root / f"PUF_{region}_summary.md",
        report
    )

    # --------------------------------------------------------
    # Plot 1 — Cross-device mean P(1)
    # --------------------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.hist(
        mean_p1,
        bins=50
    )

    plt.axvline(
        0.5,
        linestyle="--"
    )

    plt.xlabel("Cross-device mean P(1)")
    plt.ylabel("Number of bit positions")
    plt.title(
        f"PUF-{region}: Cross-Device Mean P(1)"
    )

    plt.tight_layout()

    plt.savefig(
        region_root / f"PUF_{region}_mean_p1_distribution.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Plot 2 — Cross-device standard deviation
    # --------------------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.hist(
        std_p1,
        bins=50
    )

    plt.xlabel("Cross-device standard deviation of P(1)")
    plt.ylabel("Number of bit positions")
    plt.title(
        f"PUF-{region}: Cross-Device P(1) Variation"
    )

    plt.tight_layout()

    plt.savefig(
        region_root / f"PUF_{region}_cross_device_variation.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Plot 3 — Range of P(1)
    # --------------------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.hist(
        range_p1,
        bins=50
    )

    plt.xlabel("Cross-device P(1) range")
    plt.ylabel("Number of bit positions")
    plt.title(
        f"PUF-{region}: Cross-Device P(1) Range"
    )

    plt.tight_layout()

    plt.savefig(
        region_root / f"PUF_{region}_p1_range.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Print summary
    # --------------------------------------------------------

    print()
    print(f"    PUF-{region} COMPLETE")
    print(f"    Total bits: {num_bits:,}")

    print(
        f"    Mean cross-device P(1): "
        f"{mean_p1.mean():.9f}"
    )

    print(
        f"    Mean cross-device P(1) std: "
        f"{std_p1.mean():.9f}"
    )

    print(
        f"    Identical across all devices: "
        f"{np.sum(all_devices_same):,}"
    )

    print(
        f"    |bias| >= 0.05: "
        f"{np.sum(bias_05):,}"
    )

    print(
        f"    |bias| >= 0.10: "
        f"{np.sum(bias_10):,}"
    )

    print(
        f"    Entropy >= 0.99: "
        f"{np.sum(entropy >= 0.99):,}"
    )


# ============================================================
# OVERALL DEVICE SUMMARY
# ============================================================

def create_overall_summary():

    overall_root = RESULTS_ROOT / "overall"
    overall_root.mkdir(parents=True, exist_ok=True)

    rows = []

    for region in REGIONS:

        summary_path = (
            overall_root
            / f"PUF_{region}"
            / f"PUF_{region}_summary.json"
        )

        summary = json.loads(
            summary_path.read_text(
                encoding="utf-8"
            )
        )

        rows.append({
            "region": region,

            "num_bits": summary["num_bits"],

            "mean_cross_device_p1":
                summary["cross_device_mean_p1"]["mean"],

            "median_cross_device_p1":
                summary["cross_device_mean_p1"]["median"],

            "mean_cross_device_std":
                summary["cross_device_std_p1"]["mean"],

            "identical_all_devices":
                summary["identical_across_all_devices"],

            "bias_ge_0.05":
                summary["bias_thresholds"]["abs_bias_ge_0.05"],

            "bias_ge_0.10":
                summary["bias_thresholds"]["abs_bias_ge_0.10"],

            "entropy_ge_0.99":
                summary["entropy"]["bits_entropy_ge_0.99"],

            "entropy_ge_0.95":
                summary["entropy"]["bits_entropy_ge_0.95"],
        })

    df = pd.DataFrame(rows)

    df.to_csv(
        overall_root / "region_summary.csv",
        index=False
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 06")
    print("BIT BIAS / CROSS-DEVICE UNIFORMITY")
    print("=" * 70)

    print(f"Devices: {len(DEVICES)}")
    print(f"Readings/device: {EXPECTED_READINGS:,}")
    print(f"Data root: {DATA_ROOT}")
    print(f"Results root: {RESULTS_ROOT}")

    RESULTS_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    for region in REGIONS:
        analyze_region(region)

    create_overall_summary()

    print()
    print("=" * 70)
    print("ANALYSIS 06 COMPLETE")
    print("=" * 70)

    print()
    print("Results saved to:")
    print(RESULTS_ROOT)


if __name__ == "__main__":
    main()