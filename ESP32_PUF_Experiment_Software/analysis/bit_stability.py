"""
ESP32 SRAM-PUF — ANALYSIS 05
Bit Stability / Reliability Analysis

Purpose:
    Determine how stable every individual SRAM bit is
    across 1000 repeated deep-sleep readings.

Dataset:
    9 devices
    1000 readings/device

Regions:
    PUF-A = 80 KiB = 655,360 bits
    PUF-C = 16 KiB = 131,072 bits

For every device and region:

    For each bit:
        zeros
        ones
        P(1)
        stability
        flip count

Stability definition:

    S_i = max(P(1), 1 - P(1))

Therefore:

    S = 1.0 -> perfectly stable
    S = 0.5 -> maximally unstable

Thresholds evaluated:

    >= 99%
    >= 99.5%
    >= 99.9%
    >= 99.99%

Output:

    results/
    └── 05_Bit_Stability/
        ├── device_01/
        ├── device_02/
        ├── ...
        ├── device_09/
        └── overall/

Raw data is never copied into results.
"""

from pathlib import Path
import csv
import json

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
    / "05_Bit_Stability"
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


STABILITY_THRESHOLDS = [
    0.99,
    0.995,
    0.999,
    0.9999,
]


# ============================================================
# VALIDATION
# ============================================================

if not DATA_ROOT.exists():

    raise FileNotFoundError(
        f"Data root does not exist:\n{DATA_ROOT}"
    )


RESULTS_ROOT.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# HELPERS
# ============================================================

def reading_path(
    device_num,
    reading_num,
    region,
):

    return (
        DATA_ROOT
        / f"device_{device_num:02d}"
        / "deep_sleep"
        / f"reading_{reading_num:04d}"
        / REGIONS[region]["filename"]
    )


# ============================================================
# LOAD ONE DEVICE / REGION
# ============================================================

def load_device_region(
    device_num,
    region,
):
    """
    Load all 1000 readings for one device and one region.

    Returns:

        uint8 ndarray

        shape:
            (1000, region_size_bytes)
    """

    size_bytes = (
        REGIONS[region]["size_bytes"]
    )

    data = np.empty(
        (
            NUM_READINGS,
            size_bytes,
        ),
        dtype=np.uint8,
    )

    print(
        f"    Loading device_{device_num:02d} "
        f"PUF-{region} "
        f"({NUM_READINGS:,} readings)..."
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

        if len(raw) != size_bytes:

            raise ValueError(
                f"Invalid file size:\n"
                f"{path}\n"
                f"Expected: {size_bytes:,}\n"
                f"Actual: {len(raw):,}"
            )

        data[i] = np.frombuffer(
            raw,
            dtype=np.uint8,
        )

    return data


# ============================================================
# CALCULATE BIT STABILITY
# ============================================================

def calculate_bit_stability(
    data,
):
    """
    Calculate stability of every bit.

    Input:

        shape = (1000, bytes)

    Convert to:

        shape = (1000, bits)

    For every bit:

        ones_count
        zeros_count
        P(1)
        stability
        flip_count

    Stability:

        max(P(1), 1-P(1))
    """

    # --------------------------------------------------------
    # Convert bytes -> bits
    # --------------------------------------------------------

    bits = np.unpackbits(
        data,
        axis=1,
    )

    # --------------------------------------------------------
    # Count ones across all 1000 readings
    # --------------------------------------------------------

    ones_count = bits.sum(
        axis=0,
        dtype=np.uint16,
    )

    zeros_count = (
        NUM_READINGS
        - ones_count
    )

    # --------------------------------------------------------
    # Probability of 1
    # --------------------------------------------------------

    p1 = (
        ones_count.astype(
            np.float64
        )
        / NUM_READINGS
    )

    # --------------------------------------------------------
    # Stability
    # --------------------------------------------------------

    stability = np.maximum(
        p1,
        1.0 - p1,
    )

    # --------------------------------------------------------
    # Number of readings differing
    # from the dominant value
    # --------------------------------------------------------

    flip_count = np.minimum(
        ones_count,
        zeros_count,
    )

    flip_rate = (
        flip_count.astype(
            np.float64
        )
        / NUM_READINGS
    )

    return {
        "ones_count": ones_count,
        "zeros_count": zeros_count,
        "p1": p1,
        "stability": stability,
        "flip_count": flip_count,
        "flip_rate": flip_rate,
    }


# ============================================================
# THRESHOLD STATISTICS
# ============================================================

def calculate_threshold_statistics(
    stability,
):
    """
    Calculate number and percentage of bits
    satisfying each stability threshold.
    """

    total_bits = len(
        stability
    )

    results = {}

    for threshold in STABILITY_THRESHOLDS:

        count = int(
            np.count_nonzero(
                stability >= threshold
            )
        )

        percentage = (
            count
            / total_bits
            * 100.0
        )

        threshold_name = (
            f"{threshold * 100:.2f}%"
        )

        results[threshold_name] = {
            "threshold":
                threshold,

            "threshold_percent":
                threshold * 100.0,

            "stable_bits":
                count,

            "stable_percentage":
                percentage,
        }

    return results


# ============================================================
# SUMMARY STATISTICS
# ============================================================

def calculate_summary(
    bit_statistics,
    region,
):

    stability = (
        bit_statistics["stability"]
    )

    p1 = (
        bit_statistics["p1"]
    )

    flip_rate = (
        bit_statistics["flip_rate"]
    )

    total_bits = len(
        stability
    )

    threshold_statistics = (
        calculate_threshold_statistics(
            stability
        )
    )

    return {

        "region":
            region,

        "total_bits":
            total_bits,

        "total_bits_expected":
            REGIONS[region]["size_bits"],

        "num_readings":
            NUM_READINGS,

        # ----------------------------------------------------
        # Stability
        # ----------------------------------------------------

        "mean_stability":
            float(np.mean(stability)),

        "median_stability":
            float(np.median(stability)),

        "std_stability":
            float(np.std(
                stability,
                ddof=1,
            )),

        "min_stability":
            float(np.min(stability)),

        "max_stability":
            float(np.max(stability)),

        "p01_stability":
            float(np.percentile(
                stability,
                1,
            )),

        "p05_stability":
            float(np.percentile(
                stability,
                5,
            )),

        "p25_stability":
            float(np.percentile(
                stability,
                25,
            )),

        "p75_stability":
            float(np.percentile(
                stability,
                75,
            )),

        "p95_stability":
            float(np.percentile(
                stability,
                95,
            )),

        "p99_stability":
            float(np.percentile(
                stability,
                99,
            )),

        # ----------------------------------------------------
        # Bit probability
        # ----------------------------------------------------

        "mean_p1":
            float(np.mean(p1)),

        "median_p1":
            float(np.median(p1)),

        # ----------------------------------------------------
        # Flip rate
        # ----------------------------------------------------

        "mean_flip_rate":
            float(np.mean(flip_rate)),

        "median_flip_rate":
            float(np.median(flip_rate)),

        "thresholds":
            threshold_statistics,
    }


# ============================================================
# SAVE PER-BIT CSV
# ============================================================

def save_per_bit_csv(
    path,
    bit_statistics,
):

    ones_count = (
        bit_statistics["ones_count"]
    )

    zeros_count = (
        bit_statistics["zeros_count"]
    )

    p1 = (
        bit_statistics["p1"]
    )

    stability = (
        bit_statistics["stability"]
    )

    flip_count = (
        bit_statistics["flip_count"]
    )

    flip_rate = (
        bit_statistics["flip_rate"]
    )

    total_bits = len(
        stability
    )

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.writer(f)

        writer.writerow(
            [
                "bit_index",
                "ones_count",
                "zeros_count",
                "p1",
                "stability",
                "flip_count",
                "flip_rate",
            ]
        )

        for bit_index in range(
            total_bits
        ):

            writer.writerow(
                [
                    bit_index,

                    int(
                        ones_count[bit_index]
                    ),

                    int(
                        zeros_count[bit_index]
                    ),

                    float(
                        p1[bit_index]
                    ),

                    float(
                        stability[bit_index]
                    ),

                    int(
                        flip_count[bit_index]
                    ),

                    float(
                        flip_rate[bit_index]
                    ),
                ]
            )


# ============================================================
# SAVE STABILITY DISTRIBUTION
# ============================================================

def save_stability_histogram(
    path,
    stability,
    device_num,
    region,
):

    plt.figure(
        figsize=(10, 6)
    )

    plt.hist(
        stability,
        bins=100,
    )

    plt.xlabel(
        "Bit Stability"
    )

    plt.ylabel(
        "Number of bits"
    )

    plt.title(
        f"PUF-{region} — "
        f"Device {device_num:02d} "
        "Bit Stability Distribution"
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


# ============================================================
# SAVE P1 DISTRIBUTION
# ============================================================

def save_p1_histogram(
    path,
    p1,
    device_num,
    region,
):

    plt.figure(
        figsize=(10, 6)
    )

    plt.hist(
        p1,
        bins=100,
    )

    plt.xlabel(
        "P(1)"
    )

    plt.ylabel(
        "Number of bits"
    )

    plt.title(
        f"PUF-{region} — "
        f"Device {device_num:02d} "
        "P(1) Distribution"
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


# ============================================================
# SAVE THRESHOLD PLOT
# ============================================================

def save_threshold_plot(
    path,
    threshold_statistics,
    device_num,
    region,
):

    labels = list(
        threshold_statistics.keys()
    )

    counts = [
        threshold_statistics[x][
            "stable_bits"
        ]
        for x in labels
    ]

    plt.figure(
        figsize=(10, 6)
    )

    plt.bar(
        labels,
        counts,
    )

    plt.xlabel(
        "Stability Threshold"
    )

    plt.ylabel(
        "Number of stable bits"
    )

    plt.title(
        f"PUF-{region} — "
        f"Device {device_num:02d} "
        "Stable Bits by Threshold"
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


# ============================================================
# SAVE MARKDOWN SUMMARY
# ============================================================

def write_summary_md(
    path,
    device_num,
    region,
    summary,
):

    lines = [

        f"# Analysis 05 — "
        f"PUF-{region} Bit Stability",

        "",

        f"- Device: device_{device_num:02d}",

        f"- Region: PUF-{region}",

        f"- Readings: {NUM_READINGS:,}",

        f"- Total bits: {summary['total_bits']:,}",

        "",

        "## Stability Statistics",

        "",

        "| Metric | Value |",

        "|---|---:|",

        (
            f"| Mean stability | "
            f"{summary['mean_stability']:.9f} |"
        ),

        (
            f"| Median stability | "
            f"{summary['median_stability']:.9f} |"
        ),

        (
            f"| Standard deviation | "
            f"{summary['std_stability']:.9f} |"
        ),

        (
            f"| Minimum stability | "
            f"{summary['min_stability']:.9f} |"
        ),

        (
            f"| Maximum stability | "
            f"{summary['max_stability']:.9f} |"
        ),

        (
            f"| Mean P(1) | "
            f"{summary['mean_p1']:.9f} |"
        ),

        (
            f"| Median P(1) | "
            f"{summary['median_p1']:.9f} |"
        ),

        (
            f"| Mean flip rate | "
            f"{summary['mean_flip_rate']:.9f} |"
        ),

        "",

        "## Stability Thresholds",

        "",

        "| Threshold | Stable Bits | Percentage |",

        "|---:|---:|---:|",
    ]

    for threshold_name, values in (
        summary["thresholds"].items()
    ):

        lines.append(
            f"| {threshold_name} "
            f"| {values['stable_bits']:,} "
            f"| {values['stable_percentage']:.6f}% |"
        )

    lines.extend(
        [

            "",

            "## Interpretation",

            "",

            "Bit stability measures how consistently "
            "each SRAM cell produces the same value "
            "across repeated measurements.",

            "",

            "A stability value of 1.0 indicates that "
            "the bit never changed across the "
            "1000 readings.",

            "",

            "A stability value of 0.5 indicates that "
            "the bit changed approximately equally "
            "between 0 and 1.",

            "",

            "High stability is necessary for reliable "
            "PUF authentication, but stability alone "
            "does not establish inter-device uniqueness.",
        ]
    )

    path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


# ============================================================
# ANALYZE ONE DEVICE / REGION
# ============================================================

def analyze_device_region(
    device_num,
    region,
):

    output_dir = (
        RESULTS_ROOT
        / f"device_{device_num:02d}"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print(
        "=" * 70
    )

    print(
        f"DEVICE {device_num:02d} — "
        f"PUF-{region}"
    )

    print(
        "=" * 70
    )

    # --------------------------------------------------------
    # Load
    # --------------------------------------------------------

    data = load_device_region(
        device_num,
        region,
    )

    # --------------------------------------------------------
    # Calculate
    # --------------------------------------------------------

    print(
        "    Calculating per-bit stability..."
    )

    bit_statistics = (
        calculate_bit_stability(
            data
        )
    )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    summary = calculate_summary(
        bit_statistics,
        region,
    )

    # --------------------------------------------------------
    # Save per-bit statistics
    # --------------------------------------------------------

    csv_path = (
        output_dir
        / f"{region}_per_bit_stability.csv"
    )

    print(
        f"    Saving:\n{csv_path}"
    )

    save_per_bit_csv(
        csv_path,
        bit_statistics,
    )

    # --------------------------------------------------------
    # Save JSON
    # --------------------------------------------------------

    json_path = (
        output_dir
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
    # Save Markdown
    # --------------------------------------------------------

    write_summary_md(
        output_dir
        / f"{region}_summary.md",
        device_num,
        region,
        summary,
    )

    # --------------------------------------------------------
    # Plots
    # --------------------------------------------------------

    save_stability_histogram(
        output_dir
        / f"{region}_stability_distribution.png",
        bit_statistics["stability"],
        device_num,
        region,
    )

    save_p1_histogram(
        output_dir
        / f"{region}_p1_distribution.png",
        bit_statistics["p1"],
        device_num,
        region,
    )

    save_threshold_plot(
        output_dir
        / f"{region}_stable_bits_by_threshold.png",
        summary["thresholds"],
        device_num,
        region,
    )

    # --------------------------------------------------------
    # Console summary
    # --------------------------------------------------------

    print()
    print(
        f"    Total bits: "
        f"{summary['total_bits']:,}"
    )

    print(
        f"    Mean stability: "
        f"{summary['mean_stability']:.9f}"
    )

    print(
        f"    Median stability: "
        f"{summary['median_stability']:.9f}"
    )

    print(
        f"    Mean P(1): "
        f"{summary['mean_p1']:.9f}"
    )

    print()
    print(
        "    Stable-bit counts:"
    )

    for threshold_name, values in (
        summary["thresholds"].items()
    ):

        print(
            f"      >= {threshold_name}: "
            f"{values['stable_bits']:,} "
            f"bits "
            f"({values['stable_percentage']:.4f}%)"
        )

    # Release memory before next region/device
    del data
    del bit_statistics

    return summary


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print(
        "ESP32 SRAM-PUF — ANALYSIS 05"
    )
    print(
        "BIT STABILITY / RELIABILITY"
    )
    print("=" * 70)

    print(
        f"Devices: {NUM_DEVICES}"
    )

    print(
        f"Readings/device: "
        f"{NUM_READINGS:,}"
    )

    print(
        f"Data root: {DATA_ROOT}"
    )

    print(
        f"Results root: {RESULTS_ROOT}"
    )

    all_device_summaries = []

    # ========================================================
    # ALL DEVICES
    # ========================================================

    for device_num in range(
        1,
        NUM_DEVICES + 1,
    ):

        device_summary = {
            "device":
                f"device_{device_num:02d}"
        }

        for region in ["A", "C"]:

            summary = analyze_device_region(
                device_num,
                region,
            )

            device_summary[
                f"{region}_mean_stability"
            ] = summary[
                "mean_stability"
            ]

            device_summary[
                f"{region}_median_stability"
            ] = summary[
                "median_stability"
            ]

            device_summary[
                f"{region}_mean_p1"
            ] = summary[
                "mean_p1"
            ]

            for threshold_name, values in (
                summary["thresholds"].items()
            ):

                safe_name = (
                    threshold_name
                    .replace(".", "_")
                    .replace("%", "pct")
                )

                device_summary[
                    f"{region}_stable_{safe_name}"
                ] = values[
                    "stable_bits"
                ]

                device_summary[
                    f"{region}_stable_pct_{safe_name}"
                ] = values[
                    "stable_percentage"
                ]

        all_device_summaries.append(
            device_summary
        )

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
        all_device_summaries[0].keys()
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
            all_device_summaries
        )

    # --------------------------------------------------------
    # JSON
    # --------------------------------------------------------

    overall_json = {

        "analysis":
            "05_Bit_Stability",

        "num_devices":
            NUM_DEVICES,

        "readings_per_device":
            NUM_READINGS,

        "stability_definition":
            "max(P(1), 1-P(1))",

        "thresholds":
            STABILITY_THRESHOLDS,

        "device_summaries":
            all_device_summaries,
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

        "# Analysis 05 — Bit Stability",

        "",

        "## Method",

        "",

        (
            "For every bit position, the probability of "
            "observing 1 across 1000 readings was calculated."
        ),

        "",

        (
            "Bit stability is defined as "
            "max(P(1), 1-P(1))."
        ),

        "",

        f"- Devices: {NUM_DEVICES}",

        f"- Readings/device: {NUM_READINGS:,}",

        "",

        "## Device Summary",

        "",

        (
            "| Device | "
            "A Mean Stability | "
            "C Mean Stability | "
            "A Mean P(1) | "
            "C Mean P(1) |"
        ),

        "|---|---:|---:|---:|---:|",
    ]

    for row in all_device_summaries:

        lines.append(
            f"| {row['device']} "
            f"| {row['A_mean_stability']:.9f} "
            f"| {row['C_mean_stability']:.9f} "
            f"| {row['A_mean_p1']:.9f} "
            f"| {row['C_mean_p1']:.9f} |"
        )

    lines.extend(
        [

            "",

            "## Interpretation",

            "",

            (
                "High bit stability indicates that an SRAM "
                "cell consistently produces the same response "
                "across repeated measurements."
            ),

            "",

            (
                "Stable bits are candidates for later PUF "
                "response extraction, but stability alone "
                "does not demonstrate uniqueness between "
                "different devices."
            ),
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
    # COMPLETE
    # ========================================================

    print()
    print("=" * 70)
    print("ANALYSIS 05 COMPLETE")
    print("=" * 70)

    print()
    print(
        "Results saved to:"
    )

    print(
        RESULTS_ROOT
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()