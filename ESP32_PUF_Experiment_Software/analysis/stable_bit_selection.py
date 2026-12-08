"""
ESP32 SRAM-PUF — ANALYSIS 09
STABLE-BIT SELECTION

Purpose
-------
Generate candidate PUF bit masks using temporal stability thresholds.

Thresholds:
    >= 99.00%
    >= 99.50%
    >= 99.90%
    >= 99.99%

A bit is considered stable for a device when:

    max(P(0), P(1)) >= threshold

IMPORTANT
---------
This analysis does NOT select a final production PUF mask.

It generates candidate masks and evaluates:

    1. Per-device stability
    2. Common stable bits across all devices
    3. Cross-device variation of candidate bits
    4. Usable candidate-bit counts

The final operating point is determined later after
filtered PUF characterization (Analysis 10) and authentication
simulation (Analysis 11).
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
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "09_Stable_Bit_Selection"

DEVICES = [f"device_{i:02d}" for i in range(1, 10)]

EXPECTED_READINGS = 1000

THRESHOLDS = {
    "99.00": 0.9900,
    "99.50": 0.9950,
    "99.90": 0.9990,
    "99.99": 0.9999,
}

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
    Load all 1000 readings for a device and region.
    """

    cfg = REGIONS[region]

    root = (
        DATA_ROOT
        / device
        / cfg["directory"]
    )

    files = sorted(
        root.glob(
            "reading_*/" + cfg["filename"]
        )
    )

    if len(files) != EXPECTED_READINGS:
        raise RuntimeError(
            f"{device} PUF-{region}: expected "
            f"{EXPECTED_READINGS} readings, "
            f"found {len(files)}"
        )

    readings = []

    for path in files:

        raw = path.read_bytes()

        if len(raw) != cfg["size_bytes"]:
            raise RuntimeError(
                f"Invalid file size:\n"
                f"{path}\n"
                f"Expected: {cfg['size_bytes']}\n"
                f"Actual: {len(raw)}"
            )

        readings.append(
            np.frombuffer(
                raw,
                dtype=np.uint8
            )
        )

    return np.stack(
        readings,
        axis=0
    )


def bytes_to_bits(
    data: np.ndarray
) -> np.ndarray:
    """
    Convert byte matrix to bit matrix.
    """

    return np.unpackbits(
        data,
        axis=1
    )


def save_json(
    path: Path,
    obj: dict
):

    path.write_text(
        json.dumps(
            obj,
            indent=2
        ),
        encoding="utf-8"
    )


def save_text(
    path: Path,
    text: str
):

    path.write_text(
        text,
        encoding="utf-8"
    )


# ============================================================
# DEVICE STABILITY
# ============================================================

def calculate_device_stability(
    device: str,
    region: str
):
    """
    Calculate per-bit stability for one device.

    Returns:
        stability
        p1
        bit_values
    """

    data = load_region(
        device,
        region
    )

    bits = bytes_to_bits(data)

    p1 = bits.mean(axis=0)

    stability = np.maximum(
        p1,
        1.0 - p1
    )

    return (
        stability,
        p1,
        bits,
    )


# ============================================================
# REGION ANALYSIS
# ============================================================

def analyze_region(region: str):

    print()
    print("=" * 70)
    print(
        f"ANALYSIS 09 — PUF-{region} "
        "STABLE-BIT SELECTION"
    )
    print("=" * 70)

    region_root = (
        RESULTS_ROOT
        / f"PUF_{region}"
    )

    region_root.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Load stability information for all devices
    # --------------------------------------------------------

    stability_by_device = {}
    p1_by_device = {}

    for device in DEVICES:

        print(
            f"    Processing {device} PUF-{region}..."
        )

        (
            stability,
            p1,
            _bits,
        ) = calculate_device_stability(
            device,
            region
        )

        stability_by_device[device] = stability
        p1_by_device[device] = p1

    num_bits = len(
        stability_by_device[DEVICES[0]]
    )

    # --------------------------------------------------------
    # Create arrays
    # --------------------------------------------------------

    stability_matrix = np.stack(
        [
            stability_by_device[d]
            for d in DEVICES
        ],
        axis=0
    )

    p1_matrix = np.stack(
        [
            p1_by_device[d]
            for d in DEVICES
        ],
        axis=0
    )

    # Shape:

    # stability_matrix:
    #     (9, num_bits)

    # p1_matrix:
    #     (9, num_bits)

    # --------------------------------------------------------
    # Cross-device disagreement
    # --------------------------------------------------------

    # For each bit position, calculate the fraction of
    # devices whose majority value is different from the
    # majority value of Device 01.

    majority_bits = (
        p1_matrix >= 0.5
    ).astype(np.uint8)

    reference_bits = majority_bits[0]

    cross_device_disagreement = (
        majority_bits != reference_bits
    ).mean(axis=0)

    # Number of devices that disagree with Device 01
    disagreement_count = (
        majority_bits != reference_bits
    ).sum(axis=0)

    # Number of unique majority values across devices
    unique_majority_values = np.array([
        len(np.unique(majority_bits[:, i]))
        for i in range(num_bits)
    ])

    # --------------------------------------------------------
    # Threshold analysis
    # --------------------------------------------------------

    summary_rows = []

    for threshold_name, threshold in THRESHOLDS.items():

        print()
        print(
            f"    Threshold >= {threshold_name}%"
        )

        # Candidate mask per device
        masks = (
            stability_matrix >= threshold
        )

        # Number of stable bits per device
        stable_counts = masks.sum(
            axis=1
        )

        # Bits stable on EVERY device
        common_mask = masks.all(
            axis=0
        )

        common_count = int(
            common_mask.sum()
        )

        # ----------------------------------------------------
        # Common candidate bits
        # ----------------------------------------------------

        # Cross-device variation restricted to bits that
        # are stable on every device.

        if common_count > 0:

            common_majority = (
                majority_bits[
                    :,
                    common_mask
                ]
            )

            # Number of distinct device values per bit
            common_unique_values = np.sum(
                np.ptp(
                    common_majority,
                    axis=0
                ) > 0
            )

            # Bits where all devices have the same value
            common_identical = (
                np.sum(
                    np.ptp(
                        common_majority,
                        axis=0
                    ) == 0
                )
            )

            # Pairwise device HD across common stable bits
            pairwise_hds = []

            for i in range(len(DEVICES)):
                for j in range(
                    i + 1,
                    len(DEVICES)
                ):

                    hd = np.sum(
                        common_majority[i]
                        != common_majority[j]
                    )

                    pairwise_hds.append(
                        hd
                    )

            pairwise_hds = np.asarray(
                pairwise_hds,
                dtype=np.int32
            )

            mean_common_hd = float(
                pairwise_hds.mean()
            )

            mean_common_hd_percent = (
                mean_common_hd
                / common_count
                * 100.0
            )

            median_common_hd_percent = (
                float(
                    np.median(
                        pairwise_hds
                    )
                )
                / common_count
                * 100.0
            )

        else:

            common_unique_values = 0
            common_identical = 0
            mean_common_hd = 0.0
            mean_common_hd_percent = 0.0
            median_common_hd_percent = 0.0

        # ----------------------------------------------------
        # Candidate reliability
        # ----------------------------------------------------

        # Average stability of all candidate bits,
        # measured separately for each device.

        device_candidate_stability = []

        for i, device in enumerate(
            DEVICES
        ):

            device_mask = masks[i]

            if np.any(device_mask):

                value = float(
                    stability_matrix[
                        i,
                        device_mask
                    ].mean()
                )

            else:

                value = 0.0

            device_candidate_stability.append(
                value
            )

        mean_candidate_stability = float(
            np.mean(
                device_candidate_stability
            )
        )

        # ----------------------------------------------------
        # Candidate masks
        # ----------------------------------------------------

        threshold_root = (
            region_root
            / f"threshold_{threshold_name}"
        )

        threshold_root.mkdir(
            parents=True,
            exist_ok=True
        )

        # Save per-device masks
        for i, device in enumerate(
            DEVICES
        ):

            np.save(
                threshold_root
                / f"{device}_mask.npy",
                masks[i]
            )

        # Save common mask
        np.save(
            threshold_root
            / "common_all_devices_mask.npy",
            common_mask
        )

        # Save common bit indices
        np.save(
            threshold_root
            / "common_all_devices_bit_indices.npy",
            np.flatnonzero(
                common_mask
            )
        )

        # ----------------------------------------------------
        # Threshold metadata
        # ----------------------------------------------------

        threshold_summary = {

            "region": region,

            "threshold_percent":
                float(threshold_name),

            "threshold":
                threshold,

            "num_total_bits":
                num_bits,

            "stable_bits_per_device": {
                DEVICES[i]:
                    int(stable_counts[i])
                for i in range(
                    len(DEVICES)
                )
            },

            "stable_percentage_per_device": {
                DEVICES[i]:
                    float(
                        stable_counts[i]
                        / num_bits
                        * 100.0
                    )
                for i in range(
                    len(DEVICES)
                )
            },

            "common_stable_bits_all_devices":
                common_count,

            "common_stable_percentage":
                float(
                    common_count
                    / num_bits
                    * 100.0
                ),

            "common_bits_with_device_variation":
                int(
                    common_unique_values
                ),

            "common_bits_identical_all_devices":
                int(
                    common_identical
                ),

            "mean_common_pairwise_hd_bits":
                mean_common_hd,

            "mean_common_pairwise_hd_percent":
                mean_common_hd_percent,

            "median_common_pairwise_hd_percent":
                median_common_hd_percent,

            "mean_candidate_stability":
                mean_candidate_stability,
        }

        save_json(
            threshold_root
            / "summary.json",
            threshold_summary
        )

        # ----------------------------------------------------
        # Console output
        # ----------------------------------------------------

        print(
            f"      Common stable bits: "
            f"{common_count:,}"
        )

        print(
            f"      Common stable %: "
            f"{common_count / num_bits * 100:.4f}%"
        )

        print(
            f"      Common bits with "
            f"device variation: "
            f"{common_unique_values:,}"
        )

        print(
            f"      Common bits identical "
            f"across all devices: "
            f"{common_identical:,}"
        )

        print(
            f"      Mean common-bit "
            f"pairwise HD: "
            f"{mean_common_hd:.2f} bits "
            f"({mean_common_hd_percent:.4f}%)"
        )

        print(
            f"      Mean candidate stability: "
            f"{mean_candidate_stability:.8f}"
        )

        # ----------------------------------------------------
        # Add row to global summary
        # ----------------------------------------------------

        summary_rows.append({

            "region":
                region,

            "threshold":
                float(threshold_name),

            "threshold_fraction":
                threshold,

            "total_bits":
                num_bits,

            "common_stable_bits":
                common_count,

            "common_stable_percentage":
                common_count
                / num_bits
                * 100.0,

            "common_bits_with_device_variation":
                int(
                    common_unique_values
                ),

            "common_bits_identical_all_devices":
                int(
                    common_identical
                ),

            "mean_common_pairwise_hd_bits":
                mean_common_hd,

            "mean_common_pairwise_hd_percent":
                mean_common_hd_percent,

            "median_common_pairwise_hd_percent":
                median_common_hd_percent,

            "mean_candidate_stability":
                mean_candidate_stability,

        })

    # --------------------------------------------------------
    # Save threshold comparison
    # --------------------------------------------------------

    comparison = pd.DataFrame(
        summary_rows
    )

    comparison.to_csv(
        region_root
        / "threshold_comparison.csv",
        index=False
    )

    # --------------------------------------------------------
    # Save per-bit cross-device table
    # --------------------------------------------------------

    per_bit = pd.DataFrame({

        "bit_index":
            np.arange(num_bits),

        "cross_device_disagreement":
            cross_device_disagreement,

        "devices_disagreeing_with_device_01":
            disagreement_count,

        "unique_majority_values":
            unique_majority_values,

        "cross_device_p1_mean":
            p1_matrix.mean(axis=0),

        "cross_device_p1_std":
            p1_matrix.std(axis=0),

    })

    for i, device in enumerate(
        DEVICES
    ):

        per_bit[
            f"{device}_stability"
        ] = stability_matrix[i]

        per_bit[
            f"{device}_p1"
        ] = p1_matrix[i]

    per_bit.to_csv(
        region_root
        / "per_bit_selection_metrics.csv",
        index=False
    )

    # --------------------------------------------------------
    # Plot: common stable bits by threshold
    # --------------------------------------------------------

    plt.figure(
        figsize=(10, 6)
    )

    plt.plot(
        comparison["threshold"],
        comparison["common_stable_bits"],
        marker="o"
    )

    plt.xlabel(
        "Stability threshold (%)"
    )

    plt.ylabel(
        "Bits stable on all 9 devices"
    )

    plt.title(
        f"PUF-{region}: "
        "Common Stable Bits vs Threshold"
    )

    plt.xticks(
        list(
            comparison["threshold"]
        )
    )

    plt.grid(
        True,
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        region_root
        / "common_stable_bits_vs_threshold.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Plot: mean candidate stability
    # --------------------------------------------------------

    plt.figure(
        figsize=(10, 6)
    )

    plt.plot(
        comparison["threshold"],
        comparison[
            "mean_candidate_stability"
        ],
        marker="o"
    )

    plt.xlabel(
        "Stability threshold (%)"
    )

    plt.ylabel(
        "Mean stability of candidates"
    )

    plt.title(
        f"PUF-{region}: "
        "Candidate Stability vs Threshold"
    )

    plt.xticks(
        list(
            comparison["threshold"]
        )
    )

    plt.grid(
        True,
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        region_root
        / "candidate_stability_vs_threshold.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Plot: cross-device variation
    # --------------------------------------------------------

    plt.figure(
        figsize=(10, 6)
    )

    plt.hist(
        cross_device_disagreement,
        bins=20
    )

    plt.xlabel(
        "Fraction of devices differing "
        "from Device 01"
    )

    plt.ylabel(
        "Number of bit positions"
    )

    plt.title(
        f"PUF-{region}: "
        "Cross-Device Majority Variation"
    )

    plt.tight_layout()

    plt.savefig(
        region_root
        / "cross_device_variation.png",
        dpi=200
    )

    plt.close()

    # --------------------------------------------------------
    # Markdown report
    # --------------------------------------------------------

    report = f"""# Analysis 09 — Stable-Bit Selection

## Region

PUF-{region}

## Dataset

- Devices: {len(DEVICES)}
- Readings per device: {EXPECTED_READINGS:,}
- Total bit positions: {num_bits:,}

## Thresholds evaluated

- 99.00%
- 99.50%
- 99.90%
- 99.99%

## Purpose

The purpose of this analysis is to generate candidate stable-bit
sets using multiple reliability thresholds.

A final threshold is deliberately NOT selected here.

## Important distinction

A bit can be:

- highly stable within each device, but identical across devices;
- highly stable and different between devices;
- unstable within a device;
- or both unstable and non-discriminating.

Therefore, stability alone cannot determine the final PUF mask.

## Final selection

The final operating point should be selected only after considering:

1. Within-device reliability
2. Inter-device Hamming distance
3. Cross-device uniqueness
4. Entropy/min-entropy
5. Number of usable bits
6. Authentication FAR/FRR/EER

Analysis 10 (Filtered PUF Characterization) applies these candidate
masks to the actual raw readings, and Analysis 11 (Authentication
Simulation) evaluates FAR/FRR/EER/ROC on the filtered responses.
"""

    save_text(
        region_root
        / "summary.md",
        report
    )

    print()
    print(
        f"    PUF-{region} ANALYSIS COMPLETE"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 09")
    print("STABLE-BIT SELECTION")
    print("=" * 70)

    print(
        f"Devices: {len(DEVICES)}"
    )

    print(
        f"Readings/device: "
        f"{EXPECTED_READINGS:,}"
    )

    print(
        "Thresholds: "
        + ", ".join(
            f"{x}%"
            for x in THRESHOLDS
        )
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

    print()
    print("=" * 70)
    print("ANALYSIS 09 COMPLETE")
    print("=" * 70)

    print()
    print("Results saved to:")
    print(RESULTS_ROOT)


if __name__ == "__main__":
    main()