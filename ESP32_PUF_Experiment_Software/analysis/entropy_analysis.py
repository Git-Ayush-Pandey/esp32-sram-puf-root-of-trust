"""
ESP32 SRAM-PUF — ANALYSIS 07
ENTROPY / MIN-ENTROPY

Purpose
-------
Characterize entropy of the SRAM-PUF response at two levels:

1. Temporal entropy:
   Entropy of each bit across the 1000 repeated readings
   of an individual device.

2. Cross-device entropy:
   Entropy of each bit position using the nine device-level
   P(1) values.

For every bit:

    Shannon entropy:
        H(p) = -p log2(p) - (1-p) log2(1-p)

    Min-entropy:
        H_inf(p) = -log2(max(p, 1-p))

PUF-A and PUF-C are analyzed independently.

IMPORTANT
---------
This analysis does NOT claim that the sum of per-bit entropy
is automatically equal to the number of cryptographically
extractable key bits.

Final stable-bit selection is performed later in Analysis 08.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "07_Entropy"

DEVICES = [f"device_{i:02d}" for i in range(1, 10)]

EXPECTED_READINGS = 1000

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


# ============================================================
# HELPERS
# ============================================================

def load_region(device: str, region: str) -> np.ndarray:
    """
    Load all 1000 readings for one device and one region.

    Returns:
        uint8 array:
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
                f"Invalid file size:\n"
                f"{path}\n"
                f"Expected: {cfg['size_bytes']}\n"
                f"Actual:   {len(raw)}"
            )

        data.append(
            np.frombuffer(raw, dtype=np.uint8)
        )

    return np.stack(data, axis=0)


def bytes_to_bits(data: np.ndarray) -> np.ndarray:
    """
    Convert byte matrix to bit matrix.

    Input:
        (readings, bytes)

    Output:
        (readings, bits)
    """

    return np.unpackbits(data, axis=1)


def binary_shannon_entropy(p: np.ndarray) -> np.ndarray:
    """
    Binary Shannon entropy:

        H(p) =
        -p log2(p) - (1-p) log2(1-p)

    Range:
        0 <= H <= 1
    """

    p = np.asarray(p, dtype=np.float64)

    h = np.zeros_like(p)

    mask = (p > 0.0) & (p < 1.0)

    h[mask] = (
        -p[mask] * np.log2(p[mask])
        - (1.0 - p[mask])
        * np.log2(1.0 - p[mask])
    )

    return h


def binary_min_entropy(p: np.ndarray) -> np.ndarray:
    """
    Binary min-entropy:

        H_inf(p) = -log2(max(p, 1-p))

    Range:
        0 <= H_inf <= 1
    """

    p = np.asarray(p, dtype=np.float64)

    max_probability = np.maximum(p, 1.0 - p)

    return -np.log2(max_probability)


def save_json(path: Path, obj: dict):

    path.write_text(
        json.dumps(obj, indent=2),
        encoding="utf-8"
    )


def save_text(path: Path, text: str):

    path.write_text(
        text,
        encoding="utf-8"
    )


# ============================================================
# TEMPORAL ENTROPY
# ============================================================

def analyze_device_temporal(
    device: str,
    region: str
):
    """
    Calculate entropy for every bit using the 1000 readings
    of one device.
    """

    print(
        f"    Loading {device} PUF-{region}..."
    )

    data = load_region(
        device,
        region
    )

    bits = bytes_to_bits(data)

    # P(1) over 1000 temporal readings
    p1 = bits.mean(axis=0)

    shannon = binary_shannon_entropy(p1)

    min_entropy = binary_min_entropy(p1)

    ones_count = bits.sum(axis=0).astype(np.int32)

    zeros_count = (
        EXPECTED_READINGS - ones_count
    )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    summary = {
        "device": device,
        "region": region,

        "num_readings": EXPECTED_READINGS,
        "num_bits": int(bits.shape[1]),

        "mean_p1": float(p1.mean()),
        "median_p1": float(np.median(p1)),

        "mean_shannon_entropy": float(
            shannon.mean()
        ),

        "median_shannon_entropy": float(
            np.median(shannon)
        ),

        "mean_min_entropy": float(
            min_entropy.mean()
        ),

        "median_min_entropy": float(
            np.median(min_entropy)
        ),

        "perfect_shannon_entropy_bits": int(
            np.sum(shannon == 1.0)
        ),

        "zero_shannon_entropy_bits": int(
            np.sum(shannon == 0.0)
        ),

        "shannon_entropy_ge_0.99": int(
            np.sum(shannon >= 0.99)
        ),

        "shannon_entropy_ge_0.95": int(
            np.sum(shannon >= 0.95)
        ),

        "shannon_entropy_ge_0.90": int(
            np.sum(shannon >= 0.90)
        ),

        "min_entropy_ge_0.99": int(
            np.sum(min_entropy >= 0.99)
        ),

        "min_entropy_ge_0.95": int(
            np.sum(min_entropy >= 0.95)
        ),

        "min_entropy_ge_0.90": int(
            np.sum(min_entropy >= 0.90)
        ),
    }

    return (
        p1,
        ones_count,
        zeros_count,
        shannon,
        min_entropy,
        summary,
    )


# ============================================================
# CROSS-DEVICE ENTROPY
# ============================================================

def analyze_cross_device(
    region: str,
    device_p1: np.ndarray
):
    """
    Calculate entropy across the nine physical devices.

    device_p1 shape:

        (9 devices, number_of_bits)

    We calculate the mean P(1) for each bit position and
    evaluate Shannon entropy and min-entropy of that
    cross-device distribution.
    """

    cross_device_p1 = device_p1.mean(axis=0)

    shannon = binary_shannon_entropy(
        cross_device_p1
    )

    min_entropy = binary_min_entropy(
        cross_device_p1
    )

    # --------------------------------------------------------
    # Cross-device statistics
    # --------------------------------------------------------

    summary = {
        "region": region,
        "num_devices": len(DEVICES),
        "num_bits": int(device_p1.shape[1]),

        "mean_cross_device_p1": float(
            cross_device_p1.mean()
        ),

        "median_cross_device_p1": float(
            np.median(cross_device_p1)
        ),

        "mean_shannon_entropy": float(
            shannon.mean()
        ),

        "median_shannon_entropy": float(
            np.median(shannon)
        ),

        "mean_min_entropy": float(
            min_entropy.mean()
        ),

        "median_min_entropy": float(
            np.median(min_entropy)
        ),

        "shannon_entropy_ge_0.99": int(
            np.sum(shannon >= 0.99)
        ),

        "shannon_entropy_ge_0.95": int(
            np.sum(shannon >= 0.95)
        ),

        "shannon_entropy_ge_0.90": int(
            np.sum(shannon >= 0.90)
        ),

        "min_entropy_ge_0.99": int(
            np.sum(min_entropy >= 0.99)
        ),

        "min_entropy_ge_0.95": int(
            np.sum(min_entropy >= 0.95)
        ),

        "min_entropy_ge_0.90": int(
            np.sum(min_entropy >= 0.90)
        ),
    }

    return (
        cross_device_p1,
        shannon,
        min_entropy,
        summary,
    )


# ============================================================
# MAIN REGION ANALYSIS
# ============================================================

def analyze_region(region: str):

    print()
    print("=" * 70)
    print(f"ANALYSIS 07 — PUF-{region} ENTROPY")
    print("=" * 70)

    region_root = (
        RESULTS_ROOT
        / f"PUF_{region}"
    )

    region_root.mkdir(
        parents=True,
        exist_ok=True
    )

    device_p1 = []

    device_summaries = []

    # --------------------------------------------------------
    # Analyze every device
    # --------------------------------------------------------

    for device in DEVICES:

        (
            p1,
            ones_count,
            zeros_count,
            shannon,
            min_entropy,
            summary,
        ) = analyze_device_temporal(
            device,
            region
        )

        device_p1.append(p1)

        device_summaries.append(
            summary
        )

        device_root = (
            region_root
            / device
        )

        device_root.mkdir(
            parents=True,
            exist_ok=True
        )

        # ----------------------------------------------------
        # Per-bit temporal entropy table
        # ----------------------------------------------------

        table = pd.DataFrame({
            "bit_index": np.arange(
                len(p1)
            ),

            "ones_count": ones_count,

            "zeros_count": zeros_count,

            "p1": p1,

            "shannon_entropy": shannon,

            "min_entropy": min_entropy,
        })

        table.to_csv(
            device_root
            / "per_bit_entropy.csv",
            index=False
        )

        save_json(
            device_root
            / "summary.json",
            summary
        )

        # ----------------------------------------------------
        # Shannon entropy distribution
        # ----------------------------------------------------

        plt.figure(
            figsize=(10, 6)
        )

        plt.hist(
            shannon,
            bins=50
        )

        plt.xlabel(
            "Per-bit Shannon entropy"
        )

        plt.ylabel(
            "Number of bit positions"
        )

        plt.title(
            f"{device} PUF-{region}: "
            "Temporal Shannon Entropy"
        )

        plt.tight_layout()

        plt.savefig(
            device_root
            / "shannon_entropy_distribution.png",
            dpi=200
        )

        plt.close()

        # ----------------------------------------------------
        # Min-entropy distribution
        # ----------------------------------------------------

        plt.figure(
            figsize=(10, 6)
        )

        plt.hist(
            min_entropy,
            bins=50
        )

        plt.xlabel(
            "Per-bit min-entropy"
        )

        plt.ylabel(
            "Number of bit positions"
        )

        plt.title(
            f"{device} PUF-{region}: "
            "Temporal Min-Entropy"
        )

        plt.tight_layout()

        plt.savefig(
            device_root
            / "min_entropy_distribution.png",
            dpi=200
        )

        plt.close()

        print(
            f"    {device}: "
            f"mean Shannon = "
            f"{shannon.mean():.6f}, "
            f"mean min-entropy = "
            f"{min_entropy.mean():.6f}"
        )

    # --------------------------------------------------------
    # Stack device-level P(1)
    # --------------------------------------------------------

    device_p1 = np.stack(
        device_p1,
        axis=0
    )

    # --------------------------------------------------------
    # Cross-device entropy
    # --------------------------------------------------------

    (
        cross_p1,
        cross_shannon,
        cross_min_entropy,
        cross_summary,
    ) = analyze_cross_device(
        region,
        device_p1
    )

    # --------------------------------------------------------
    # Cross-device per-bit table
    # --------------------------------------------------------

    cross_table = pd.DataFrame({
        "bit_index": np.arange(
            len(cross_p1)
        ),

        "cross_device_mean_p1":
            cross_p1,

        "cross_device_shannon_entropy":
            cross_shannon,

        "cross_device_min_entropy":
            cross_min_entropy,
    })

    for i, device in enumerate(DEVICES):

        cross_table[
            f"{device}_p1"
        ] = device_p1[i]

    cross_table.to_csv(
        region_root
        / "cross_device_entropy.csv",
        index=False
    )

    save_json(
        region_root
        / "cross_device_summary.json",
        cross_summary
    )

    # --------------------------------------------------------
    # Device summary CSV
    # --------------------------------------------------------

    device_summary_df = pd.DataFrame(
        device_summaries
    )

    device_summary_df.to_csv(
        region_root
        / "device_summary.csv",
        index=False
    )

    # --------------------------------------------------------
    # Cross-device Shannon plot
    # --------------------------------------------------------

    plt.figure(
        figsize=(10, 6)
    )

    plt.hist(
        cross_shannon,
        bins=50
    )

    plt.xlabel(
        "Cross-device Shannon entropy"
    )

    plt.ylabel(
        "Number of bit positions"
    )

    plt.title(
        f"PUF-{region}: "
        "Cross-Device Shannon Entropy"
    )

    plt.tight_layout()

    plt.savefig(
        region_root
        / "cross_device_shannon_entropy.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Cross-device min-entropy plot
    # --------------------------------------------------------

    plt.figure(
        figsize=(10, 6)
    )

    plt.hist(
        cross_min_entropy,
        bins=50
    )

    plt.xlabel(
        "Cross-device min-entropy"
    )

    plt.ylabel(
        "Number of bit positions"
    )

    plt.title(
        f"PUF-{region}: "
        "Cross-Device Min-Entropy"
    )

    plt.tight_layout()

    plt.savefig(
        region_root
        / "cross_device_min_entropy.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Print cross-device summary
    # --------------------------------------------------------

    print()
    print(
        f"    PUF-{region} CROSS-DEVICE ENTROPY"
    )

    print(
        f"    Mean Shannon entropy: "
        f"{cross_shannon.mean():.6f}"
    )

    print(
        f"    Mean min-entropy: "
        f"{cross_min_entropy.mean():.6f}"
    )

    print(
        f"    Shannon >= 0.99: "
        f"{np.sum(cross_shannon >= 0.99):,}"
    )

    print(
        f"    Shannon >= 0.95: "
        f"{np.sum(cross_shannon >= 0.95):,}"
    )

    print(
        f"    Min-entropy >= 0.99: "
        f"{np.sum(cross_min_entropy >= 0.99):,}"
    )

    print(
        f"    Min-entropy >= 0.95: "
        f"{np.sum(cross_min_entropy >= 0.95):,}"
    )


# ============================================================
# OVERALL REPORT
# ============================================================

def create_overall_report():

    overall = []

    for region in REGIONS:

        summary_path = (
            RESULTS_ROOT
            / f"PUF_{region}"
            / "cross_device_summary.json"
        )

        summary = json.loads(
            summary_path.read_text(
                encoding="utf-8"
            )
        )

        overall.append({
            "region": region,

            "num_bits":
                summary["num_bits"],

            "mean_cross_device_p1":
                summary[
                    "mean_cross_device_p1"
                ],

            "mean_shannon_entropy":
                summary[
                    "mean_shannon_entropy"
                ],

            "mean_min_entropy":
                summary[
                    "mean_min_entropy"
                ],

            "shannon_ge_0.99":
                summary[
                    "shannon_entropy_ge_0.99"
                ],

            "shannon_ge_0.95":
                summary[
                    "shannon_entropy_ge_0.95"
                ],

            "shannon_ge_0.90":
                summary[
                    "shannon_entropy_ge_0.90"
                ],

            "min_entropy_ge_0.99":
                summary[
                    "min_entropy_ge_0.99"
                ],

            "min_entropy_ge_0.95":
                summary[
                    "min_entropy_ge_0.95"
                ],

            "min_entropy_ge_0.90":
                summary[
                    "min_entropy_ge_0.90"
                ],
        })

    df = pd.DataFrame(
        overall
    )

    df.to_csv(
        RESULTS_ROOT
        / "overall_region_summary.csv",
        index=False
    )

    report = """# Analysis 07 — Entropy / Min-Entropy

## Purpose

This analysis characterizes the entropy of the SRAM-PUF response.

Two different perspectives are evaluated:

1. Temporal entropy within each device across 1000 repeated
   measurements.
2. Cross-device entropy of each bit position across the nine
   ESP32 devices.

## Shannon Entropy

For a binary bit with P(1)=p:

H(p) = -p log2(p) - (1-p) log2(1-p)

The maximum is 1 bit when p=0.5.

## Min-Entropy

H_inf(p) = -log2(max(p, 1-p))

Min-entropy provides a more conservative measure because it
depends on the most likely outcome.

## Important Interpretation

High temporal entropy is not necessarily desirable for a PUF,
because a PUF must also be reproducible.

Therefore:

- Temporal stability/reliability is evaluated in Analysis 05.
- Cross-device variation is evaluated in Analysis 06 and Analysis 04.
- Final stable-bit selection is performed in Analysis 08.
- Filtered PUF quality is evaluated in Analysis 09.

The entropy values in this analysis must therefore not be
interpreted as the final cryptographically extractable key
length.
"""

    save_text(
        RESULTS_ROOT
        / "overall_report.md",
        report
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 07")
    print("ENTROPY / MIN-ENTROPY")
    print("=" * 70)

    print(
        f"Devices: {len(DEVICES)}"
    )

    print(
        f"Readings/device: "
        f"{EXPECTED_READINGS:,}"
    )

    print(
        f"Data root: {DATA_ROOT}"
    )

    print(
        f"Results root: {RESULTS_ROOT}"
    )

    RESULTS_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    for region in REGIONS:

        analyze_region(
            region
        )

    create_overall_report()

    print()
    print("=" * 70)
    print("ANALYSIS 07 COMPLETE")
    print("=" * 70)

    print()
    print("Results saved to:")

    print(
        RESULTS_ROOT
    )


if __name__ == "__main__":
    main()