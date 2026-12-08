"""
ESP32 SRAM-PUF — ANALYSIS 04
Inter-Device Hamming Distance

Purpose:
    Measure uniqueness between different ESP32 devices.

Dataset:
    9 devices
    1000 readings/device

For every unique device pair:
    Compare every reading of device A against every
    reading of device B.

Number of device pairs:
    C(9, 2) = 36

Comparisons per device pair:
    1000 x 1000 = 1,000,000

Total:
    36,000,000 comparisons per region
    72,000,000 comparisons for A + C

Regions:
    PUF-A = 80 KiB
    PUF-C = 16 KiB

Input:
    data_v2/device_XX/deep_sleep/reading_XXXX/A.bin
    data_v2/device_XX/deep_sleep/reading_XXXX/C.bin

Output:
    results/04_Inter_Device_Hamming_Distance/
        pair_device_01_device_02/
        ...
        pair_device_08_device_09/
        overall/

No raw data is copied to results.
"""

from pathlib import Path
import csv
import json
import time

import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"

RESULTS_ROOT = (
    SOFTWARE_ROOT
    / "results"
    / "04_Inter_Device_Hamming_Distance"
)

NUM_DEVICES = 9
NUM_READINGS = 1000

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


# ============================================================
# BYTE POPCOUNT TABLE
# ============================================================

BIT_COUNTS = np.array(
    [bin(i).count("1") for i in range(256)],
    dtype=np.uint8,
)


# ============================================================
# HELPERS
# ============================================================

def reading_path(device_num, reading_num, region):
    return (
        DATA_ROOT
        / f"device_{device_num:02d}"
        / "deep_sleep"
        / f"reading_{reading_num:04d}"
        / REGIONS[region]["filename"]
    )


def load_all_readings(device_num, region):
    """
    Load all readings for one device and one region.

    Returns:
        shape = (1000, region_size_bytes)
    """

    expected_size = REGIONS[region]["size_bytes"]

    data = np.empty(
        (NUM_READINGS, expected_size),
        dtype=np.uint8,
    )

    print(
        f"        Loading "
        f"{NUM_READINGS} readings..."
    )

    for i in range(NUM_READINGS):

        reading_num = i + 1

        path = reading_path(
            device_num,
            reading_num,
            region,
        )

        if not path.exists():
            raise FileNotFoundError(
                f"Missing file:\n{path}"
            )

        raw = path.read_bytes()

        if len(raw) != expected_size:
            raise ValueError(
                f"Invalid size:\n"
                f"{path}\n"
                f"Expected: {expected_size}\n"
                f"Actual: {len(raw)}"
            )

        data[i] = np.frombuffer(
            raw,
            dtype=np.uint8,
        )

    return data


def calculate_cross_device_hd(
    device_a,
    device_b,
):
    """
    Calculate all N x N cross-device Hamming distances.

    If each device has 1000 readings:

        1000 x 1000 = 1,000,000 comparisons

    Returns:
        uint32 array with shape (1000, 1000)
    """

    n_a = device_a.shape[0]
    n_b = device_b.shape[0]

    result = np.empty(
        (n_a, n_b),
        dtype=np.uint32,
    )

    print(
        f"        Calculating "
        f"{n_a * n_b:,} cross-device comparisons..."
    )

    for i in range(n_a):

        current = device_a[i]

        # XOR this reading against every reading
        # of the other device.
        xor_data = np.bitwise_xor(
            device_b,
            current,
        )

        hd = BIT_COUNTS[
            xor_data
        ].sum(
            axis=1,
            dtype=np.uint32,
        )

        result[i] = hd

        if (i + 1) % 100 == 0:
            print(
                f"          Progress: "
                f"{i + 1}/{n_a} readings"
            )

    return result


def calculate_statistics(
    hd_values,
    total_bits,
):
    """
    Calculate statistical properties of
    inter-device Hamming distance.
    """

    values = hd_values.astype(
        np.float64
    )

    normalized = (
        values
        / total_bits
        * 100.0
    )

    return {
        "number_of_comparisons":
            int(values.size),

        "mean_hd_bits":
            float(np.mean(values)),

        "median_hd_bits":
            float(np.median(values)),

        "std_hd_bits":
            float(np.std(values, ddof=1)),

        "min_hd_bits":
            int(np.min(values)),

        "max_hd_bits":
            int(np.max(values)),

        "p01_hd_bits":
            float(np.percentile(values, 1)),

        "p05_hd_bits":
            float(np.percentile(values, 5)),

        "p25_hd_bits":
            float(np.percentile(values, 25)),

        "p75_hd_bits":
            float(np.percentile(values, 75)),

        "p95_hd_bits":
            float(np.percentile(values, 95)),

        "p99_hd_bits":
            float(np.percentile(values, 99)),

        "mean_hd_percent":
            float(np.mean(normalized)),

        "median_hd_percent":
            float(np.median(normalized)),

        "std_hd_percent":
            float(np.std(normalized, ddof=1)),

        "min_hd_percent":
            float(np.min(normalized)),

        "max_hd_percent":
            float(np.max(normalized)),

        "p01_hd_percent":
            float(np.percentile(normalized, 1)),

        "p05_hd_percent":
            float(np.percentile(normalized, 5)),

        "p25_hd_percent":
            float(np.percentile(normalized, 25)),

        "p75_hd_percent":
            float(np.percentile(normalized, 75)),

        "p95_hd_percent":
            float(np.percentile(normalized, 95)),

        "p99_hd_percent":
            float(np.percentile(normalized, 99)),
    }


def save_histogram(
    path,
    hd_values,
    region,
    device_a,
    device_b,
):
    """
    Save inter-device HD distribution.
    """

    plt.figure(figsize=(10, 6))

    plt.hist(
        hd_values,
        bins=60,
    )

    plt.xlabel(
        "Hamming Distance (bits)"
    )

    plt.ylabel(
        "Number of comparisons"
    )

    plt.title(
        f"PUF-{region}: "
        f"Device {device_a:02d} vs "
        f"Device {device_b:02d}"
    )

    plt.grid(
        axis="y",
        alpha=0.3,
    )

    plt.tight_layout()

    plt.savefig(
        path,
        dpi=200,
    )

    plt.close()


def save_normalized_histogram(
    path,
    hd_values,
    total_bits,
    region,
    device_a,
    device_b,
):
    """
    Save normalized HD distribution.
    """

    normalized = (
        hd_values.astype(np.float64)
        / total_bits
        * 100.0
    )

    plt.figure(figsize=(10, 6))

    plt.hist(
        normalized,
        bins=60,
    )

    plt.xlabel(
        "Normalized Hamming Distance (%)"
    )

    plt.ylabel(
        "Number of comparisons"
    )

    plt.title(
        f"PUF-{region}: "
        f"Device {device_a:02d} vs "
        f"Device {device_b:02d}"
    )

    plt.grid(
        axis="y",
        alpha=0.3,
    )

    plt.tight_layout()

    plt.savefig(
        path,
        dpi=200,
    )

    plt.close()


def write_pair_summary_md(
    path,
    device_a,
    device_b,
    region,
    summary,
):
    text = f"""# PUF-{region}: Device {device_a:02d} vs Device {device_b:02d}

## Comparison

- Device A: device_{device_a:02d}
- Device B: device_{device_b:02d}
- Readings per device: {NUM_READINGS:,}
- Total comparisons: {summary["number_of_comparisons"]:,}
- Region size: {summary["region_size_bytes"]:,} bytes
- Region size: {summary["region_size_bits"]:,} bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | {summary["mean_hd_bits"]:.3f} bits |
| Median | {summary["median_hd_bits"]:.3f} bits |
| Standard deviation | {summary["std_hd_bits"]:.3f} bits |
| Minimum | {summary["min_hd_bits"]:,} bits |
| Maximum | {summary["max_hd_bits"]:,} bits |
| 1st percentile | {summary["p01_hd_bits"]:.3f} bits |
| 5th percentile | {summary["p05_hd_bits"]:.3f} bits |
| 25th percentile | {summary["p25_hd_bits"]:.3f} bits |
| 75th percentile | {summary["p75_hd_bits"]:.3f} bits |
| 95th percentile | {summary["p95_hd_bits"]:.3f} bits |
| 99th percentile | {summary["p99_hd_bits"]:.3f} bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | {summary["mean_hd_percent"]:.9f}% |
| Median | {summary["median_hd_percent"]:.9f}% |
| Standard deviation | {summary["std_hd_percent"]:.9f}% |
| Minimum | {summary["min_hd_percent"]:.9f}% |
| Maximum | {summary["max_hd_percent"]:.9f}% |
| 1st percentile | {summary["p01_hd_percent"]:.9f}% |
| 5th percentile | {summary["p05_hd_percent"]:.9f}% |
| 25th percentile | {summary["p25_hd_percent"]:.9f}% |
| 75th percentile | {summary["p75_hd_percent"]:.9f}% |
| 95th percentile | {summary["p95_hd_percent"]:.9f}% |
| 99th percentile | {summary["p99_hd_percent"]:.9f}% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
"""


    path.write_text(
        text,
        encoding="utf-8",
    )


# ============================================================
# ONE DEVICE PAIR + REGION
# ============================================================

def analyze_device_pair_region(
    device_a,
    device_b,
    region,
    cache,
):
    pair_name = (
        f"pair_device_{device_a:02d}_"
        f"device_{device_b:02d}"
    )

    output_dir = (
        RESULTS_ROOT
        / pair_name
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print(
        f"    PUF-{region}: "
        f"Device {device_a:02d} "
        f"vs Device {device_b:02d}"
    )

    start = time.perf_counter()

    # --------------------------------------------------------
    # Load or reuse device data
    # --------------------------------------------------------

    if device_a not in cache:
        cache[device_a] = load_all_readings(
            device_a,
            region,
        )

    if device_b not in cache:
        cache[device_b] = load_all_readings(
            device_b,
            region,
        )

    readings_a = cache[device_a]
    readings_b = cache[device_b]

    # --------------------------------------------------------
    # Calculate all 1,000,000 comparisons
    # --------------------------------------------------------

    hd_matrix = calculate_cross_device_hd(
        readings_a,
        readings_b,
    )

    hd_values = hd_matrix.reshape(-1)

    expected = (
        NUM_READINGS
        * NUM_READINGS
    )

    if len(hd_values) != expected:
        raise RuntimeError(
            f"Comparison count mismatch: "
            f"expected {expected}, "
            f"got {len(hd_values)}"
        )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    summary = calculate_statistics(
        hd_values,
        REGIONS[region]["size_bits"],
    )

    elapsed = (
        time.perf_counter()
        - start
    )

    summary.update(
        {
            "device_a":
                f"device_{device_a:02d}",

            "device_b":
                f"device_{device_b:02d}",

            "region":
                region,

            "num_readings_device_a":
                NUM_READINGS,

            "num_readings_device_b":
                NUM_READINGS,

            "region_size_bytes":
                REGIONS[region]["size_bytes"],

            "region_size_bits":
                REGIONS[region]["size_bits"],

            "analysis_time_seconds":
                float(elapsed),
        }
    )

    # --------------------------------------------------------
    # Save complete numerical matrix
    # --------------------------------------------------------

    np.save(
        output_dir
        / f"{region}_pairwise_hd.npy",
        hd_matrix,
    )

    # --------------------------------------------------------
    # Save JSON
    # --------------------------------------------------------

    (
        output_dir
        / f"{region}_summary.json"
    ).write_text(
        json.dumps(
            summary,
            indent=2,
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # Save Markdown
    # --------------------------------------------------------

    write_pair_summary_md(
        output_dir
        / f"{region}_summary.md",
        device_a,
        device_b,
        region,
        summary,
    )

    # --------------------------------------------------------
    # Plots
    # --------------------------------------------------------

    save_histogram(
        output_dir
        / f"{region}_hd_distribution.png",
        hd_values,
        region,
        device_a,
        device_b,
    )

    save_normalized_histogram(
        output_dir
        / f"{region}_normalized_hd_distribution.png",
        hd_values,
        REGIONS[region]["size_bits"],
        region,
        device_a,
        device_b,
    )

    print(
        f"        Comparisons: "
        f"{len(hd_values):,}"
    )

    print(
        f"        Mean HD: "
        f"{summary['mean_hd_bits']:.3f} bits "
        f"({summary['mean_hd_percent']:.6f}%)"
    )

    print(
        f"        Median HD: "
        f"{summary['median_hd_bits']:.3f} bits "
        f"({summary['median_hd_percent']:.6f}%)"
    )

    print(
        f"        Time: "
        f"{elapsed:.2f} seconds"
    )

    return summary


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print(
        "ESP32 SRAM-PUF — ANALYSIS 04"
    )
    print(
        "EXHAUSTIVE INTER-DEVICE "
        "HAMMING DISTANCE"
    )
    print("=" * 70)

    device_pairs = (
        NUM_DEVICES
        * (NUM_DEVICES - 1)
        // 2
    )

    comparisons_per_pair = (
        NUM_READINGS
        * NUM_READINGS
    )

    total_per_region = (
        device_pairs
        * comparisons_per_pair
    )

    total_all_regions = (
        total_per_region
        * len(REGIONS)
    )

    print(
        f"Devices: {NUM_DEVICES}"
    )

    print(
        f"Unique device pairs: "
        f"{device_pairs}"
    )

    print(
        f"Readings/device: "
        f"{NUM_READINGS}"
    )

    print(
        f"Comparisons/device pair/region: "
        f"{comparisons_per_pair:,}"
    )

    print(
        f"Total comparisons/region: "
        f"{total_per_region:,}"
    )

    print(
        f"Total A + C comparisons: "
        f"{total_all_regions:,}"
    )

    print(
        f"Data root    : {DATA_ROOT}"
    )

    print(
        f"Results root : {RESULTS_ROOT}"
    )

    print()

    RESULTS_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    overall_start = time.perf_counter()

    # Each region has separate cached data because
    # A and C have different sizes.
    region_caches = {
        "A": {},
        "C": {},
    }

    all_summaries = []

    # ========================================================
    # DEVICE PAIRS
    # ========================================================

    for device_a in range(
        1,
        NUM_DEVICES,
    ):

        for device_b in range(
            device_a + 1,
            NUM_DEVICES + 1,
        ):

            print()
            print(
                "=" * 70
            )

            print(
                f"DEVICE PAIR: "
                f"{device_a:02d} vs "
                f"{device_b:02d}"
            )

            print(
                "=" * 70
            )

            pair_summary = {
                "device_a":
                    f"device_{device_a:02d}",

                "device_b":
                    f"device_{device_b:02d}",
            }

            for region in ["A", "C"]:

                summary = (
                    analyze_device_pair_region(
                        device_a,
                        device_b,
                        region,
                        region_caches[region],
                    )
                )

                pair_summary.update(
                    {
                        f"{region}_comparisons":
                            summary[
                                "number_of_comparisons"
                            ],

                        f"{region}_mean_hd_bits":
                            summary[
                                "mean_hd_bits"
                            ],

                        f"{region}_mean_hd_percent":
                            summary[
                                "mean_hd_percent"
                            ],

                        f"{region}_median_hd_percent":
                            summary[
                                "median_hd_percent"
                            ],

                        f"{region}_std_hd_percent":
                            summary[
                                "std_hd_percent"
                            ],

                        f"{region}_p05_hd_percent":
                            summary[
                                "p05_hd_percent"
                            ],

                        f"{region}_p95_hd_percent":
                            summary[
                                "p95_hd_percent"
                            ],
                    }
                )

            all_summaries.append(
                pair_summary
            )

    # ========================================================
    # OVERALL RESULTS
    # ========================================================

    overall_dir = (
        RESULTS_ROOT / "overall"
    )

    overall_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    overall_elapsed = (
        time.perf_counter()
        - overall_start
    )

    # --------------------------------------------------------
    # Device-pair summary CSV
    # --------------------------------------------------------

    fieldnames = list(
        all_summaries[0].keys()
    )

    with (
        overall_dir
        / "device_pair_summary.csv"
    ).open(
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        writer.writerows(
            all_summaries
        )

    # --------------------------------------------------------
    # Combined distribution across all device pairs
    # --------------------------------------------------------

    combined = {
        "A": [],
        "C": [],
    }

    print()
    print(
        "Building combined inter-device statistics..."
    )

    for device_a in range(
        1,
        NUM_DEVICES,
    ):

        for device_b in range(
            device_a + 1,
            NUM_DEVICES + 1,
        ):

            pair_name = (
                f"pair_device_{device_a:02d}_"
                f"device_{device_b:02d}"
            )

            pair_dir = (
                RESULTS_ROOT / pair_name
            )

            for region in ["A", "C"]:

                path = (
                    pair_dir
                    / f"{region}_pairwise_hd.npy"
                )

                matrix = np.load(
                    path,
                    mmap_mode="r",
                )

                combined[region].append(
                    matrix.reshape(-1)
                )

    combined_summaries = {}

    for region in ["A", "C"]:

        all_values = np.concatenate(
            combined[region]
        )

        summary = calculate_statistics(
            all_values,
            REGIONS[region]["size_bits"],
        )

        combined_summaries[region] = summary

        np.save(
            overall_dir
            / f"{region}_all_inter_device_hd.npy",
            all_values,
        )

        # Combined histogram
        plt.figure(figsize=(10, 6))

        plt.hist(
            all_values,
            bins=80,
        )

        plt.xlabel(
            "Hamming Distance (bits)"
        )

        plt.ylabel(
            "Number of comparisons"
        )

        plt.title(
            f"PUF-{region} — "
            "All Inter-Device Comparisons"
        )

        plt.grid(
            axis="y",
            alpha=0.3,
        )

        plt.tight_layout()

        plt.savefig(
            overall_dir
            / f"{region}_all_inter_device_distribution.png",
            dpi=200,
        )

        plt.close()

    # --------------------------------------------------------
    # Overall JSON
    # --------------------------------------------------------

    overall_json = {
        "analysis":
            "04_Inter_Device_Hamming_Distance",

        "method":
            "Exhaustive all-pairs cross-device comparison",

        "num_devices":
            NUM_DEVICES,

        "readings_per_device":
            NUM_READINGS,

        "unique_device_pairs":
            device_pairs,

        "comparisons_per_device_pair":
            comparisons_per_pair,

        "total_comparisons_per_region":
            total_per_region,

        "total_comparisons_all_regions":
            total_all_regions,

        "total_execution_time_seconds":
            overall_elapsed,

        "combined_statistics":
            combined_summaries,

        "device_pair_statistics":
            all_summaries,
    }

    (
        overall_dir
        / "overall_summary.json"
    ).write_text(
        json.dumps(
            overall_json,
            indent=2,
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # Overall Markdown report
    # --------------------------------------------------------

    lines = [
        "# Analysis 04 — "
        "Inter-Device Hamming Distance",
        "",
        f"- Devices: {NUM_DEVICES}",
        f"- Unique device pairs: {device_pairs}",
        f"- Readings/device: {NUM_READINGS:,}",
        (
            "- Comparisons/device pair/region: "
            f"{comparisons_per_pair:,}"
        ),
        (
            "- Total comparisons/region: "
            f"{total_per_region:,}"
        ),
        (
            "- Total A + C comparisons: "
            f"{total_all_regions:,}"
        ),
        "",
        "## Combined Statistics",
        "",
        "| Region | Mean HD (%) | Median (%) | Std (%) | Min (%) | Max (%) |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for region in ["A", "C"]:

        s = combined_summaries[region]

        lines.append(
            f"| PUF-{region} "
            f"| {s['mean_hd_percent']:.6f} "
            f"| {s['median_hd_percent']:.6f} "
            f"| {s['std_hd_percent']:.6f} "
            f"| {s['min_hd_percent']:.6f} "
            f"| {s['max_hd_percent']:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Device-Pair Results",
            "",
            "| Pair | A Mean HD (%) | C Mean HD (%) |",
            "|---|---:|---:|",
        ]
    )

    for row in all_summaries:

        lines.append(
            f"| {row['device_a']} vs "
            f"{row['device_b']} "
            f"| {row['A_mean_hd_percent']:.6f} "
            f"| {row['C_mean_hd_percent']:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "Inter-device Hamming distance measures uniqueness "
            "between physically different ESP32 devices.",
            "",
            "For an ideal unbiased PUF, the normalized "
            "inter-device Hamming distance should approach "
            "50%.",
            "",
            "The most important comparison is the separation "
            "between the intra-device distribution from "
            "Analysis 03 and the inter-device distribution "
            "from this analysis.",
        ]
    )

    (
        overall_dir
        / "overall_report.md"
    ).write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    # ========================================================
    # FINISHED
    # ========================================================

    print()
    print("=" * 70)
    print(
        "ANALYSIS 04 COMPLETE"
    )
    print("=" * 70)

    print(
        f"Unique device pairs: "
        f"{device_pairs}"
    )

    print(
        f"Comparisons per pair/region: "
        f"{comparisons_per_pair:,}"
    )

    print(
        f"Total comparisons per region: "
        f"{total_per_region:,}"
    )

    print(
        f"Total A+C comparisons: "
        f"{total_all_regions:,}"
    )

    print(
        f"Total execution time: "
        f"{overall_elapsed:.2f} seconds"
    )

    print()
    print(
        "Results saved to:"
    )
    print(
        RESULTS_ROOT
    )


if __name__ == "__main__":
    main()