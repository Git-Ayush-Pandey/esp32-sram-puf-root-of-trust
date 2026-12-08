from __future__ import annotations

import csv
import json
from pathlib import Path
from datetime import datetime

import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# Configuration
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "02_Raw_Response_Statistics"

DEVICES = [f"device_{i:02d}" for i in range(1, 10)]

EXPECTED_READINGS = 1000

REGIONS = {
    "A": {
        "filename": "A.bin",
        "size_bytes": 80 * 1024,
    },
    "C": {
        "filename": "C.bin",
        "size_bytes": 16 * 1024,
    },
}


# ============================================================
# Utility functions
# ============================================================

def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def save_histogram(
    probabilities: np.ndarray,
    title: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(10, 6))

    plt.hist(
        probabilities,
        bins=50,
        edgecolor="black",
    )

    plt.xlabel("P(bit = 1)")
    plt.ylabel("Number of bit positions")
    plt.title(title)

    plt.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


# ============================================================
# Data loading
# ============================================================

def get_reading_directories(device: str) -> list[Path]:
    deep_sleep_dir = DATA_ROOT / device / "deep_sleep"

    if not deep_sleep_dir.is_dir():
        raise FileNotFoundError(
            f"Deep-sleep directory not found: {deep_sleep_dir}"
        )

    reading_dirs = sorted(
        [
            p
            for p in deep_sleep_dir.iterdir()
            if p.is_dir()
            and p.name.startswith("reading_")
        ],
        key=lambda p: int(p.name.split("_")[1]),
    )

    if len(reading_dirs) != EXPECTED_READINGS:
        raise ValueError(
            f"{device}: expected {EXPECTED_READINGS} readings, "
            f"found {len(reading_dirs)}"
        )

    return reading_dirs


def load_region_data(
    reading_dirs: list[Path],
    filename: str,
    expected_size: int,
) -> np.ndarray:
    """
    Load all readings for one region.

    Returns:
        uint8 NumPy array with shape:

        (1000, number_of_bytes)
    """

    data = np.empty(
        (
            len(reading_dirs),
            expected_size,
        ),
        dtype=np.uint8,
    )

    for index, reading_dir in enumerate(reading_dirs):

        file_path = reading_dir / filename

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Missing file: {file_path}"
            )

        file_size = file_path.stat().st_size

        if file_size != expected_size:
            raise ValueError(
                f"Wrong file size: {file_path}\n"
                f"Expected: {expected_size}\n"
                f"Actual:   {file_size}"
            )

        with file_path.open("rb") as f:
            raw = f.read()

        data[index] = np.frombuffer(
            raw,
            dtype=np.uint8,
        )

    return data


# ============================================================
# Bit conversion
# ============================================================

def bytes_to_bits(data: np.ndarray) -> np.ndarray:
    """
    Convert byte matrix to bit matrix.

    Input:
        shape = (readings, bytes)

    Output:
        shape = (readings, bytes * 8)

    Bits are represented as uint8 values 0/1.
    """

    return np.unpackbits(
        data,
        axis=1,
        bitorder="big",
    )


# ============================================================
# Statistics
# ============================================================

def calculate_statistics(bits: np.ndarray) -> dict:
    """
    Calculate raw bit statistics.

    bits:
        shape = (readings, bit_positions)
    """

    number_of_readings, number_of_bits = bits.shape

    ones_per_bit = bits.sum(axis=0).astype(np.int64)

    zeros_per_bit = (
        number_of_readings - ones_per_bit
    )

    p_one = (
        ones_per_bit / number_of_readings
    )

    p_zero = (
        zeros_per_bit / number_of_readings
    )

    always_zero = ones_per_bit == 0
    always_one = ones_per_bit == number_of_readings
    variable = ~(
        always_zero | always_one
    )

    # Overall bit population
    total_ones = int(bits.sum())
    total_bits = int(bits.size)
    total_zeros = total_bits - total_ones

    overall_p_one = total_ones / total_bits
    overall_p_zero = total_zeros / total_bits

    statistics = {
        "number_of_readings": int(number_of_readings),
        "number_of_bits": int(number_of_bits),
        "total_bits_observed": total_bits,
        "total_ones": total_ones,
        "total_zeros": total_zeros,
        "overall_p_one": overall_p_one,
        "overall_p_zero": overall_p_zero,

        "always_zero_bits": int(always_zero.sum()),
        "always_one_bits": int(always_one.sum()),
        "variable_bits": int(variable.sum()),

        "always_zero_percentage": (
            100.0 * always_zero.mean()
        ),

        "always_one_percentage": (
            100.0 * always_one.mean()
        ),

        "variable_percentage": (
            100.0 * variable.mean()
        ),

        "p_one_mean": float(np.mean(p_one)),
        "p_one_median": float(np.median(p_one)),
        "p_one_std": float(np.std(p_one)),
        "p_one_min": float(np.min(p_one)),
        "p_one_max": float(np.max(p_one)),
    }

    return statistics, p_one


# ============================================================
# Per-bit CSV
# ============================================================

def create_per_bit_rows(
    p_one: np.ndarray,
    number_of_readings: int,
) -> list[dict]:

    rows = []

    for bit_index, probability in enumerate(p_one):

        ones = int(round(
            probability * number_of_readings
        ))

        zeros = number_of_readings - ones

        rows.append({
            "bit_index": bit_index,
            "ones": ones,
            "zeros": zeros,
            "p_one": float(probability),
            "p_zero": float(1.0 - probability),
            "is_always_zero": probability == 0.0,
            "is_always_one": probability == 1.0,
            "is_variable": (
                probability > 0.0
                and probability < 1.0
            ),
        })

    return rows


# ============================================================
# Device analysis
# ============================================================

def analyze_device(device: str) -> dict:

    print(f"\n[ANALYZE] {device}")

    result_dir = RESULTS_ROOT / device
    result_dir.mkdir(parents=True, exist_ok=True)

    reading_dirs = get_reading_directories(device)

    device_summary = {
        "device": device,
        "number_of_readings": len(reading_dirs),
        "regions": {},
    }

    for region_name, region_config in REGIONS.items():

        print(
            f"  Loading PUF-{region_name}..."
        )

        data = load_region_data(
            reading_dirs=reading_dirs,
            filename=region_config["filename"],
            expected_size=region_config["size_bytes"],
        )

        print(
            f"  Converting PUF-{region_name} "
            f"to bit matrix..."
        )

        bits = bytes_to_bits(data)

        print(
            f"  Calculating PUF-{region_name} "
            f"statistics..."
        )

        statistics, p_one = calculate_statistics(bits)

        statistics["region"] = region_name
        statistics["size_bytes"] = region_config["size_bytes"]
        statistics["size_bits"] = (
            region_config["size_bytes"] * 8
        )

        device_summary["regions"][region_name] = statistics

        # ----------------------------------------------------
        # Save summary
        # ----------------------------------------------------

        write_json(
            result_dir / f"{region_name}_statistics.json",
            statistics,
        )

        # ----------------------------------------------------
        # Save per-bit statistics
        # ----------------------------------------------------

        rows = create_per_bit_rows(
            p_one,
            len(reading_dirs),
        )

        write_csv(
            result_dir / f"{region_name}_per_bit_statistics.csv",
            rows,
            [
                "bit_index",
                "ones",
                "zeros",
                "p_one",
                "p_zero",
                "is_always_zero",
                "is_always_one",
                "is_variable",
            ],
        )

        # ----------------------------------------------------
        # Histogram
        # ----------------------------------------------------

        save_histogram(
            p_one,
            f"{device} — PUF-{region_name} "
            f"Per-Bit P(1)",
            result_dir / f"{region_name}_p1_distribution.png",
        )

        # ----------------------------------------------------
        # Console summary
        # ----------------------------------------------------

        print(
            f"    Bits              : "
            f"{statistics['number_of_bits']:,}"
        )

        print(
            f"    Total 0s          : "
            f"{statistics['total_zeros']:,}"
        )

        print(
            f"    Total 1s          : "
            f"{statistics['total_ones']:,}"
        )

        print(
            f"    Overall P(1)      : "
            f"{statistics['overall_p_one']:.6f}"
        )

        print(
            f"    Always-0 bits     : "
            f"{statistics['always_zero_bits']:,}"
        )

        print(
            f"    Always-1 bits     : "
            f"{statistics['always_one_bits']:,}"
        )

        print(
            f"    Variable bits     : "
            f"{statistics['variable_bits']:,}"
        )

    # --------------------------------------------------------
    # Device summary
    # --------------------------------------------------------

    write_json(
        result_dir / "summary.json",
        device_summary,
    )

    write_device_markdown(
        device,
        device_summary,
        result_dir / "summary.md",
    )

    return device_summary


# ============================================================
# Markdown report
# ============================================================

def write_device_markdown(
    device: str,
    summary: dict,
    output_path: Path,
) -> None:

    lines = [
        f"# {device} — Raw Response Statistics",
        "",
        f"- Readings analyzed: "
        f"{summary['number_of_readings']:,}",
        "",
        "| Metric | PUF-A | PUF-C |",
        "|---|---:|---:|",
    ]

    metrics = [
        ("Number of bits", "number_of_bits"),
        ("Total zeros", "total_zeros"),
        ("Total ones", "total_ones"),
        ("Overall P(0)", "overall_p_zero"),
        ("Overall P(1)", "overall_p_one"),
        ("Always-zero bits", "always_zero_bits"),
        ("Always-one bits", "always_one_bits"),
        ("Variable bits", "variable_bits"),
        ("Always-zero %", "always_zero_percentage"),
        ("Always-one %", "always_one_percentage"),
        ("Variable %", "variable_percentage"),
        ("Mean per-bit P(1)", "p_one_mean"),
        ("Median per-bit P(1)", "p_one_median"),
        ("Std. dev. per-bit P(1)", "p_one_std"),
        ("Minimum per-bit P(1)", "p_one_min"),
        ("Maximum per-bit P(1)", "p_one_max"),
    ]

    for label, key in metrics:

        a_value = summary["regions"]["A"][key]
        c_value = summary["regions"]["C"][key]

        if isinstance(a_value, float):
            a_text = f"{a_value:.8f}"
            c_text = f"{c_value:.8f}"
        else:
            a_text = f"{a_value:,}"
            c_text = f"{c_value:,}"

        lines.append(
            f"| {label} | {a_text} | {c_text} |"
        )

    write_text(
        output_path,
        "\n".join(lines) + "\n",
    )


# ============================================================
# Overall analysis
# ============================================================

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        f.write(text)


def main() -> None:

    start_time = datetime.now()

    RESULTS_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 02")
    print("RAW RESPONSE STATISTICS")
    print("=" * 70)

    print(f"Data root    : {DATA_ROOT}")
    print(f"Results root : {RESULTS_ROOT}")

    all_summaries = []

    for device in DEVICES:

        summary = analyze_device(device)

        all_summaries.append(summary)

    # ========================================================
    # Overall device table
    # ========================================================

    overall_dir = RESULTS_ROOT / "overall"
    overall_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    device_rows = []

    for summary in all_summaries:

        row = {
            "device": summary["device"],
            "readings": summary["number_of_readings"],
        }

        for region in ["A", "C"]:

            stats = summary["regions"][region]

            row[f"{region}_overall_p1"] = (
                stats["overall_p_one"]
            )

            row[f"{region}_overall_p0"] = (
                stats["overall_p_zero"]
            )

            row[f"{region}_always_zero"] = (
                stats["always_zero_bits"]
            )

            row[f"{region}_always_one"] = (
                stats["always_one_bits"]
            )

            row[f"{region}_variable"] = (
                stats["variable_bits"]
            )

            row[f"{region}_variable_percentage"] = (
                stats["variable_percentage"]
            )

        device_rows.append(row)

    write_csv(
        overall_dir / "device_summary.csv",
        device_rows,
        [
            "device",
            "readings",

            "A_overall_p1",
            "A_overall_p0",
            "A_always_zero",
            "A_always_one",
            "A_variable",
            "A_variable_percentage",

            "C_overall_p1",
            "C_overall_p0",
            "C_always_zero",
            "C_always_one",
            "C_variable",
            "C_variable_percentage",
        ],
    )

    # ========================================================
    # Overall JSON
    # ========================================================

    overall_summary = {
        "analysis": "02_Raw_Response_Statistics",
        "timestamp": start_time.isoformat(),
        "devices": DEVICES,
        "number_of_devices": len(DEVICES),
        "readings_per_device": EXPECTED_READINGS,
        "total_readings": (
            len(DEVICES) * EXPECTED_READINGS
        ),
        "regions": {
            "A": REGIONS["A"],
            "C": REGIONS["C"],
        },
        "device_results": all_summaries,
    }

    write_json(
        overall_dir / "overall_summary.json",
        overall_summary,
    )

    # ========================================================
    # Overall Markdown
    # ========================================================

    lines = [
        "# Analysis 02 — Raw Response Statistics",
        "",
        "## Dataset",
        "",
        f"- Devices: {len(DEVICES)}",
        f"- Readings per device: {EXPECTED_READINGS}",
        f"- Total readings: "
        f"{len(DEVICES) * EXPECTED_READINGS}",
        "",
        "## Device Summary",
        "",
        "| Device | A P(1) | A Variable % | "
        "C P(1) | C Variable % |",
        "|---|---:|---:|---:|---:|",
    ]

    for summary in all_summaries:

        a = summary["regions"]["A"]
        c = summary["regions"]["C"]

        lines.append(
            f"| {summary['device']} | "
            f"{a['overall_p_one']:.6f} | "
            f"{a['variable_percentage']:.4f}% | "
            f"{c['overall_p_one']:.6f} | "
            f"{c['variable_percentage']:.4f}% |"
        )

    lines.extend([
        "",
        "## Interpretation",
        "",
        "This analysis characterizes the raw SRAM response "
        "before any stable-bit filtering.",
        "",
        "The results should not yet be interpreted as a "
        "final PUF entropy or authentication result.",
        "",
        "Subsequent analyses will evaluate intra-device "
        "reliability, inter-device uniqueness, bit stability, "
        "bias, entropy, stable-bit selection, and authentication "
        "performance.",
        "",
    ])

    write_text(
        overall_dir / "overall_summary.md",
        "\n".join(lines),
    )

    # ========================================================
    # Finish
    # ========================================================

    print()
    print("=" * 70)
    print("ANALYSIS 02 COMPLETE")
    print("=" * 70)

    print(
        f"Devices analyzed : {len(all_summaries)}/{len(DEVICES)}"
    )

    print(
        f"Readings/device  : {EXPECTED_READINGS}"
    )

    print(
        f"Results saved to : {RESULTS_ROOT}"
    )


if __name__ == "__main__":
    main()