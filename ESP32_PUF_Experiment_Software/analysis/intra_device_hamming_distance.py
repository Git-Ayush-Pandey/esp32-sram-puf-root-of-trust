"""
ESP32 SRAM-PUF — ANALYSIS 03
Exhaustive Intra-Device Hamming Distance

For each device:
    Compare every unique pair among 1000 readings.

Number of pairs:
    C(1000, 2) = 499,500 pairs per device per region

Regions:
    PUF-A = 80 KiB
    PUF-C = 16 KiB

Input:
    data_v2/device_XX/deep_sleep/reading_XXXX/A.bin
    data_v2/device_XX/deep_sleep/reading_XXXX/C.bin

Output:
    results/03_Intra_Device_Hamming_Distance/
        device_01/
        ...
        device_09/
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
    / "03_Intra_Device_Hamming_Distance"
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
# BYTE POPCOUNT LOOKUP TABLE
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
    Load all 1000 readings for one device and one region.

    Returns:
        numpy array with shape:
            (1000, region_size_bytes)
    """

    expected_size = REGIONS[region]["size_bytes"]

    data = np.empty(
        (NUM_READINGS, expected_size),
        dtype=np.uint8,
    )

    print(
        f"        Loading {NUM_READINGS} "
        f"PUF-{region} readings..."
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
                f"Expected: {expected_size} bytes\n"
                f"Actual:   {len(raw)} bytes"
            )

        data[i] = np.frombuffer(
            raw,
            dtype=np.uint8,
        )

    return data


def calculate_all_pair_hd(readings):
    """
    Calculate Hamming distance for every unique pair.

    For N readings:
        number of pairs = N * (N - 1) / 2

    Returns:
        numpy array containing one HD value per pair.
    """

    n = readings.shape[0]

    number_of_pairs = n * (n - 1) // 2

    print(
        f"        Calculating "
        f"{number_of_pairs:,} pairwise distances..."
    )

    hd_values = np.empty(
        number_of_pairs,
        dtype=np.uint32,
    )

    position = 0

    # --------------------------------------------------------
    # Compare reading i against every reading after i.
    #
    # Example:
    #
    # i = 0:
    #   0 vs 1
    #   0 vs 2
    #   ...
    #   0 vs 999
    #
    # i = 1:
    #   1 vs 2
    #   1 vs 3
    #   ...
    #
    # This gives every unique pair exactly once.
    # --------------------------------------------------------

    for i in range(n - 1):

        current = readings[i]

        remaining = readings[i + 1:]

        # XOR current reading against all remaining readings.
        xor_data = np.bitwise_xor(
            remaining,
            current,
        )

        # Convert every XOR byte into its number of set bits.
        pair_hd = BIT_COUNTS[xor_data].sum(
            axis=1,
            dtype=np.uint32,
        )

        count = len(pair_hd)

        hd_values[
            position:position + count
        ] = pair_hd

        position += count

        # Progress every 100 iterations.
        if (i + 1) % 100 == 0:
            print(
                f"          Progress: "
                f"{i + 1}/{n - 1} reference readings"
            )

    return hd_values


def calculate_statistics(
    hd_values,
    total_bits,
):
    """
    Calculate statistical summary of pairwise HD.
    """

    hd_values_float = hd_values.astype(
        np.float64
    )

    normalized = (
        hd_values_float
        / total_bits
        * 100.0
    )

    return {
        "number_of_pairs": int(len(hd_values)),

        "mean_hd_bits": float(
            np.mean(hd_values_float)
        ),

        "median_hd_bits": float(
            np.median(hd_values_float)
        ),

        "std_hd_bits": float(
            np.std(
                hd_values_float,
                ddof=1,
            )
        ),

        "min_hd_bits": int(
            np.min(hd_values)
        ),

        "max_hd_bits": int(
            np.max(hd_values)
        ),

        "p01_hd_bits": float(
            np.percentile(
                hd_values_float,
                1,
            )
        ),

        "p05_hd_bits": float(
            np.percentile(
                hd_values_float,
                5,
            )
        ),

        "p25_hd_bits": float(
            np.percentile(
                hd_values_float,
                25,
            )
        ),

        "p75_hd_bits": float(
            np.percentile(
                hd_values_float,
                75,
            )
        ),

        "p95_hd_bits": float(
            np.percentile(
                hd_values_float,
                95,
            )
        ),

        "p99_hd_bits": float(
            np.percentile(
                hd_values_float,
                99,
            )
        ),

        "mean_hd_percent": float(
            np.mean(normalized)
        ),

        "median_hd_percent": float(
            np.median(normalized)
        ),

        "std_hd_percent": float(
            np.std(
                normalized,
                ddof=1,
            )
        ),

        "min_hd_percent": float(
            np.min(normalized)
        ),

        "max_hd_percent": float(
            np.max(normalized)
        ),

        "p01_hd_percent": float(
            np.percentile(
                normalized,
                1,
            )
        ),

        "p05_hd_percent": float(
            np.percentile(
                normalized,
                5,
            )
        ),

        "p25_hd_percent": float(
            np.percentile(
                normalized,
                25,
            )
        ),

        "p75_hd_percent": float(
            np.percentile(
                normalized,
                75,
            )
        ),

        "p95_hd_percent": float(
            np.percentile(
                normalized,
                95,
            )
        ),

        "p99_hd_percent": float(
            np.percentile(
                normalized,
                99,
            )
        ),
    }


def save_pairwise_csv(
    path,
    hd_values,
    total_bits,
    num_readings,
):
    """
    Save every pair explicitly.

    This produces 499,500 rows for 1000 readings.
    """

    print(
        f"        Writing pairwise CSV..."
    )

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.writer(f)

        writer.writerow(
            [
                "reading_1",
                "reading_2",
                "hamming_distance_bits",
                "hamming_distance_percent",
            ]
        )

        index = 0

        for i in range(num_readings - 1):

            for j in range(i + 1, num_readings):

                hd = int(
                    hd_values[index]
                )

                hd_percent = (
                    hd
                    / total_bits
                    * 100.0
                )

                writer.writerow(
                    [
                        i + 1,
                        j + 1,
                        hd,
                        f"{hd_percent:.9f}",
                    ]
                )

                index += 1


def save_distribution_plot(
    path,
    hd_values,
    region,
    device_num,
):
    """
    Save pairwise HD distribution.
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
        "Number of reading pairs"
    )

    plt.title(
        f"Device {device_num:02d} — "
        f"PUF-{region} "
        f"Intra-Device Hamming Distance"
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


def save_normalized_plot(
    path,
    hd_values,
    region,
    device_num,
    total_bits,
):
    """
    Save normalized HD distribution.
    """

    hd_percent = (
        hd_values.astype(np.float64)
        / total_bits
        * 100.0
    )

    plt.figure(figsize=(10, 6))

    plt.hist(
        hd_percent,
        bins=60,
    )

    plt.xlabel(
        "Normalized Hamming Distance (%)"
    )

    plt.ylabel(
        "Number of reading pairs"
    )

    plt.title(
        f"Device {device_num:02d} — "
        f"PUF-{region} "
        f"Normalized Intra-Device HD"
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


def write_markdown(
    path,
    device_num,
    region,
    summary,
):
    text = f"""# Device {device_num:02d} — PUF-{region}
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: {NUM_READINGS:,}
- Unique reading pairs: {summary["number_of_pairs"]:,}
- Region size: {summary["region_size_bytes"]:,} bytes
- Region size: {summary["region_size_bits"]:,} bits

### Hamming Distance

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

### Normalized Hamming Distance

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

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
"""

    path.write_text(
        text,
        encoding="utf-8",
    )


# ============================================================
# ANALYZE ONE DEVICE + REGION
# ============================================================

def analyze_device_region(
    device_num,
    region,
):
    device_output = (
        RESULTS_ROOT
        / f"device_{device_num:02d}"
    )

    device_output.mkdir(
        parents=True,
        exist_ok=True,
    )

    print(
        f"    PUF-{region}"
    )

    start_time = time.perf_counter()

    # --------------------------------------------------------
    # Load readings
    # --------------------------------------------------------

    readings = load_all_readings(
        device_num,
        region,
    )

    # --------------------------------------------------------
    # Calculate all pairs
    # --------------------------------------------------------

    hd_values = calculate_all_pair_hd(
        readings
    )

    expected_pairs = (
        NUM_READINGS
        * (NUM_READINGS - 1)
        // 2
    )

    if len(hd_values) != expected_pairs:
        raise RuntimeError(
            f"Pair count mismatch: "
            f"expected {expected_pairs}, "
            f"got {len(hd_values)}"
        )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    summary = calculate_statistics(
        hd_values,
        REGIONS[region]["size_bits"],
    )

    summary.update(
        {
            "device": f"device_{device_num:02d}",
            "region": region,
            "num_readings": NUM_READINGS,
            "region_size_bytes":
                REGIONS[region]["size_bytes"],
            "region_size_bits":
                REGIONS[region]["size_bits"],
        }
    )

    elapsed = (
        time.perf_counter()
        - start_time
    )

    summary["analysis_time_seconds"] = (
        float(elapsed)
    )

    # --------------------------------------------------------
    # Save pairwise HD values
    # --------------------------------------------------------

    npy_path = (
        device_output
        / f"{region}_pairwise_hd.npy"
    )

    np.save(
        npy_path,
        hd_values,
    )

    # --------------------------------------------------------
    # Save detailed pairwise CSV
    # --------------------------------------------------------

    csv_path = (
        device_output
        / f"{region}_pairwise_hd.csv"
    )

    save_pairwise_csv(
        csv_path,
        hd_values,
        REGIONS[region]["size_bits"],
        NUM_READINGS,
    )

    # --------------------------------------------------------
    # JSON
    # --------------------------------------------------------

    json_path = (
        device_output
        / f"{region}_summary.json"
    )

    json_path.write_text(
        json.dumps(
            summary,
            indent=2,
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # Markdown
    # --------------------------------------------------------

    md_path = (
        device_output
        / f"{region}_summary.md"
    )

    write_markdown(
        md_path,
        device_num,
        region,
        summary,
    )

    # --------------------------------------------------------
    # Plots
    # --------------------------------------------------------

    save_distribution_plot(
        device_output
        / f"{region}_hd_distribution.png",
        hd_values,
        region,
        device_num,
    )

    save_normalized_plot(
        device_output
        / f"{region}_normalized_hd_distribution.png",
        hd_values,
        region,
        device_num,
        REGIONS[region]["size_bits"],
    )

    print(
        f"        Pairs: "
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
        "ESP32 SRAM-PUF — ANALYSIS 03"
    )
    print(
        "EXHAUSTIVE INTRA-DEVICE "
        "HAMMING DISTANCE"
    )
    print("=" * 70)

    print(
        f"Devices      : {NUM_DEVICES}"
    )

    print(
        f"Readings/device: {NUM_READINGS}"
    )

    print(
        f"Pairs/device/region: "
        f"{NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
    )

    print(
        f"Regions      : A + C"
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

    all_summaries = []

    overall_start = time.perf_counter()

    # ========================================================
    # PROCESS DEVICES
    # ========================================================

    for device_num in range(
        1,
        NUM_DEVICES + 1,
    ):

        print(
            "-" * 70
        )

        print(
            f"[DEVICE {device_num:02d}]"
        )

        print(
            "-" * 70
        )

        device_summary = {
            "device":
                f"device_{device_num:02d}"
        }

        for region in ["A", "C"]:

            summary = analyze_device_region(
                device_num,
                region,
            )

            device_summary.update(
                {
                    f"{region}_pairs":
                        summary["number_of_pairs"],

                    f"{region}_mean_hd_bits":
                        summary["mean_hd_bits"],

                    f"{region}_mean_hd_percent":
                        summary["mean_hd_percent"],

                    f"{region}_median_hd_bits":
                        summary["median_hd_bits"],

                    f"{region}_median_hd_percent":
                        summary["median_hd_percent"],

                    f"{region}_std_hd_bits":
                        summary["std_hd_bits"],

                    f"{region}_p05_hd_percent":
                        summary["p05_hd_percent"],

                    f"{region}_p95_hd_percent":
                        summary["p95_hd_percent"],
                }
            )

        all_summaries.append(
            device_summary
        )

        print()

    # ========================================================
    # OVERALL
    # ========================================================

    overall_dir = (
        RESULTS_ROOT / "overall"
    )

    overall_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # --------------------------------------------------------
    # CSV
    # --------------------------------------------------------

    fieldnames = list(
        all_summaries[0].keys()
    )

    with (
        overall_dir
        / "device_summary.csv"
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
    # JSON
    # --------------------------------------------------------

    overall_elapsed = (
        time.perf_counter()
        - overall_start
    )

    overall_json = {
        "analysis":
            "03_Intra_Device_Hamming_Distance",

        "method":
            "Exhaustive all-pairs comparison",

        "num_devices":
            NUM_DEVICES,

        "readings_per_device":
            NUM_READINGS,

        "pairs_per_device_per_region":
            NUM_READINGS
            * (NUM_READINGS - 1)
            // 2,

        "total_pairs_per_region":
            NUM_DEVICES
            * NUM_READINGS
            * (NUM_READINGS - 1)
            // 2,

        "total_pairs_all_regions":
            NUM_DEVICES
            * 2
            * NUM_READINGS
            * (NUM_READINGS - 1)
            // 2,

        "total_analysis_time_seconds":
            overall_elapsed,

        "devices":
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
    # Markdown
    # --------------------------------------------------------

    lines = [
        "# Analysis 03 — "
        "Exhaustive Intra-Device Hamming Distance",
        "",
        f"- Devices: {NUM_DEVICES}",
        f"- Readings/device: {NUM_READINGS:,}",
        (
            "- Pairs/device/region: "
            f"{NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
        ),
        (
            "- Total pairs/region: "
            f"{NUM_DEVICES * NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
        ),
        (
            "- Total A + C pairs: "
            f"{NUM_DEVICES * 2 * NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
        ),
        "",
        "## Device Summary",
        "",
        "| Device | A Mean HD (%) | A Median (%) | "
        "C Mean HD (%) | C Median (%) |",
        "|---|---:|---:|---:|---:|",
    ]

    for row in all_summaries:

        lines.append(
            f"| {row['device']} "
            f"| {row['A_mean_hd_percent']:.6f} "
            f"| {row['A_median_hd_percent']:.6f} "
            f"| {row['C_mean_hd_percent']:.6f} "
            f"| {row['C_median_hd_percent']:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Method",
            "",
            "Every unique pair of repeated readings from the "
            "same physical device was compared.",
            "",
            "For N readings, the number of unique pairs is:",
            "",
            "C(N,2) = N(N-1)/2",
            "",
            "For 1000 readings this gives 499,500 pairs per "
            "device per region.",
            "",
            "The resulting intra-device distribution measures "
            "repeatability/reliability of the SRAM response.",
            "",
            "Inter-device uniqueness is evaluated separately "
            "in Analysis 04.",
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

    print("=" * 70)
    print(
        "ANALYSIS 03 COMPLETE"
    )
    print("=" * 70)

    print(
        f"Total A pairs: "
        f"{NUM_DEVICES * NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
    )

    print(
        f"Total C pairs: "
        f"{NUM_DEVICES * NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
    )

    print(
        f"Total A+C pairs: "
        f"{NUM_DEVICES * 2 * NUM_READINGS * (NUM_READINGS - 1) // 2:,}"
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