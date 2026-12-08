"""
ESP32 SRAM-PUF — ANALYSIS 08
POPULATION-LEVEL BIT-STATE ANALYSIS

Purpose
-------
Characterize every physical SRAM bit position across the complete
9-device x 1000-reading population.

For every bit position and every device, compute:
    - ones count
    - zeros count
    - P(1)
    - stability = max(P(1), P(0))

Then summarize each physical bit across devices:
    - stable-at-99% device count
    - stable-at-99.5% device count
    - stable-at-99.9% device count
    - stable-at-99.99% device count
    - stable-1 device count
    - stable-0 device count
    - unstable device count
    - total 1 observations across all 9000 observations
    - total 0 observations across all 9000 observations
    - total observations from unstable devices
    - P(1) over the full population
    - stable-value balance / population discrimination indicators

IMPORTANT
---------
"Stable in a device" and "same stable value across devices" are
different concepts. This analysis preserves both.

A bit that is stable-1 on one device and stable-0 on another is
potentially very useful for a PUF, even though it is not common-value
stable across the population.

This analysis does NOT select the final 4-KB PUF.
"""

from __future__ import annotations

from pathlib import Path
import json
import csv
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "08_Population_Bit_State"

DEVICES = [f"device_{i:02d}" for i in range(1, 10)]
NUM_READINGS = 1000

REGIONS = {
    "A": {"filename": "A.bin", "size_bytes": 80 * 1024},
    "C": {"filename": "C.bin", "size_bytes": 16 * 1024},
}

THRESHOLDS = {
    "99.00": 0.9900,
    "99.50": 0.9950,
    "99.90": 0.9990,
    "99.99": 0.9999,
}


def load_region(device: str, region: str) -> np.ndarray:
    cfg = REGIONS[region]
    root = DATA_ROOT / device / "deep_sleep"
    files = sorted(root.glob("reading_*"), key=lambda p: p.name)
    if len(files) != NUM_READINGS:
        raise RuntimeError(
            f"{device} {region}: expected {NUM_READINGS} readings, found {len(files)}"
        )

    expected = cfg["size_bytes"]
    out = np.empty((NUM_READINGS, expected), dtype=np.uint8)

    for i, rd in enumerate(files):
        path = rd / cfg["filename"]
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}")
        data = path.read_bytes()
        if len(data) != expected:
            raise RuntimeError(
                f"{path}: expected {expected} bytes, found {len(data)}"
            )
        out[i] = np.frombuffer(data, dtype=np.uint8)

    return out


def bytes_to_bit_counts(data: np.ndarray) -> np.ndarray:
    """
    Return ones count per bit position over all readings.

    Shape:
        input  = (1000, Nbytes)
        output = (Nbits,)
    """
    bits = np.unpackbits(data, axis=1, bitorder="big")
    return bits.sum(axis=0, dtype=np.uint32)


def analyze_region(region: str) -> dict:
    print(f"\n{'=' * 70}")
    print(f"POPULATION BIT-STATE ANALYSIS — PUF-{region}")
    print(f"{'=' * 70}")

    region_root = RESULTS_ROOT / f"PUF_{region}"
    region_root.mkdir(parents=True, exist_ok=True)

    per_device_ones = []
    per_device_stability = []

    for device in DEVICES:
        print(f"[LOAD] {device} PUF-{region} ...")
        data = load_region(device, region)
        ones = bytes_to_bit_counts(data)
        zeros = NUM_READINGS - ones
        p1 = ones.astype(np.float64) / NUM_READINGS
        stability = np.maximum(p1, 1.0 - p1)

        per_device_ones.append(ones)
        per_device_stability.append(stability)

    ones_matrix = np.stack(per_device_ones, axis=0)       # D x bits
    stability_matrix = np.stack(per_device_stability, axis=0)
    zeros_matrix = NUM_READINGS - ones_matrix

    total_bits = ones_matrix.shape[1]

    # ------------------------------------------------------------
    # Per-threshold stable-1 / stable-0 / unstable split.
    #
    # Previously this split (which devices are stable *and* which
    # value they are stable at) was only computed at the 99% bar;
    # 99.5/99.9/99.99 only reported a bare "stable device count"
    # with no same-value/different-value breakdown. That made it
    # impossible to say e.g. "5 of the 7 devices stable at 99.9%
    # are stable-1 and 2 are stable-0". This block makes the same
    # explicit stable-1/stable-0/unstable split for every candidate
    # threshold, computed independently (no threshold's logic is
    # derived by reusing another threshold's mask).
    # ------------------------------------------------------------

    exact_stable1 = (ones_matrix == NUM_READINGS)
    exact_stable0 = (ones_matrix == 0)
    exact_unstable = ~(exact_stable1 | exact_stable0)

    # Exact 100%-stable counts (unchanged from before).
    exact_stable1_devices = exact_stable1.sum(axis=0).astype(np.uint8)
    exact_stable0_devices = exact_stable0.sum(axis=0).astype(np.uint8)
    exact_unstable_devices = exact_unstable.sum(axis=0).astype(np.uint8)

    total_ones = ones_matrix.sum(axis=0, dtype=np.uint64)
    total_zeros = zeros_matrix.sum(axis=0, dtype=np.uint64)

    mean_p1 = ones_matrix.mean(axis=0) / NUM_READINGS
    device_p1_std = (ones_matrix.astype(np.float64) / NUM_READINGS).std(axis=0)

    # threshold_key -> column-name suffix, e.g. "99.50" -> "99_5"
    SUFFIX = {
        "99.00": "99",
        "99.50": "99_5",
        "99.90": "99_9",
        "99.99": "99_99",
    }

    per_threshold = {}
    for key, value in THRESHOLDS.items():
        suffix = SUFFIX[key]

        # A bit is "stable" on a device at this threshold if its
        # stability (max(P1,P0)) meets the bar.
        stable_mask = stability_matrix >= value

        # Its dominant stable value at THIS threshold, computed
        # explicitly from the ones-count rather than inherited from
        # any other threshold's classification.
        value_is_one = ones_matrix >= (NUM_READINGS * value)

        stable_1_devices = stable_mask & value_is_one
        stable_0_devices = stable_mask & ~value_is_one

        stable_1_count = stable_1_devices.sum(axis=0).astype(np.uint8)
        stable_0_count = stable_0_devices.sum(axis=0).astype(np.uint8)
        unstable_count_t = (~stable_mask).sum(axis=0).astype(np.uint8)
        stable_device_count = stable_mask.sum(axis=0).astype(np.uint8)
        disagreement = np.minimum(stable_1_count, stable_0_count).astype(np.uint8)

        unstable_ones_t = np.where(~stable_mask, ones_matrix, 0).sum(
            axis=0, dtype=np.uint64
        )
        unstable_zeros_t = np.where(~stable_mask, zeros_matrix, 0).sum(
            axis=0, dtype=np.uint64
        )

        per_threshold[suffix] = {
            "stable_mask": stable_mask,
            "stable_1_count": stable_1_count,
            "stable_0_count": stable_0_count,
            "unstable_count": unstable_count_t,
            "stable_device_count": stable_device_count,
            "disagreement": disagreement,
            "unstable_ones": unstable_ones_t,
            "unstable_zeros": unstable_zeros_t,
        }

    # Kept for backward compatibility with the rest of this function
    # (histograms below use the 99% masks/counts by name).
    stable99_1_count = per_threshold["99"]["stable_1_count"]
    stable99_0_count = per_threshold["99"]["stable_0_count"]
    stable99_device_count = per_threshold["99"]["stable_device_count"]

    rows = []
    for bit in range(total_bits):
        row = {
            "bit_index": bit,
            "stable_1_devices_100": int(exact_stable1_devices[bit]),
            "stable_0_devices_100": int(exact_stable0_devices[bit]),
            "unstable_devices_100": int(exact_unstable_devices[bit]),
            "total_ones_all_9000": int(total_ones[bit]),
            "total_zeros_all_9000": int(total_zeros[bit]),
            "population_p1": float(mean_p1[bit]),
            "device_p1_std": float(device_p1_std[bit]),
        }

        for suffix, t in per_threshold.items():
            row[f"stable_1_devices_{suffix}"] = int(t["stable_1_count"][bit])
            row[f"stable_0_devices_{suffix}"] = int(t["stable_0_count"][bit])
            row[f"unstable_devices_{suffix}"] = int(t["unstable_count"][bit])
            row[f"stable_devices_{suffix}_total"] = int(t["stable_device_count"][bit])
            row[f"stable_{suffix}_value_disagreement"] = int(t["disagreement"][bit])
            row[f"unstable_ones_{suffix}"] = int(t["unstable_ones"][bit])
            row[f"unstable_zeros_{suffix}"] = int(t["unstable_zeros"][bit])

        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(region_root / "population_bit_state.csv", index=False)

    summary = {
        "region": region,
        "devices": DEVICES,
        "num_devices": len(DEVICES),
        "readings_per_device": NUM_READINGS,
        "total_bits": total_bits,
        "total_observations": len(DEVICES) * NUM_READINGS,
        "exact_100_percent_common_same_value": int(
            ((exact_stable1_devices == len(DEVICES)) |
             (exact_stable0_devices == len(DEVICES))).sum()
        ),
        "exact_100_percent_stable_in_all_devices": int(
            ((exact_stable1_devices + exact_stable0_devices) == len(DEVICES)).sum()
        ),
        "threshold_counts_across_all_devices": {
            # Number of bit positions where EVERY device meets this
            # stability bar (regardless of which value it is stable at).
            key: int(np.all(stability_matrix >= value, axis=0).sum())
            for key, value in THRESHOLDS.items()
        },
    }

    # Explicit useful population categories at 99% (kept for backward
    # compatibility with anything already reading this key).
    summary["population_categories_99"] = {
        "all_9_stable_and_same_value": int(
            ((stable99_1_count == 9) | (stable99_0_count == 9)).sum()
        ),
        "all_9_stable_with_both_values_present": int(
            ((stable99_1_count > 0) & (stable99_0_count > 0)).sum()
        ),
        "at_least_8_stable": int((stable99_device_count >= 8).sum()),
        "at_least_7_stable": int((stable99_device_count >= 7).sum()),
    }

    # The same population categories, computed independently for
    # every candidate threshold (99.5% / 99.9% / 99.99%), so the
    # stable-1/stable-0 split isn't only visible at the 99% bar.
    summary["population_categories_by_threshold"] = {}
    for key in THRESHOLDS:
        suffix = SUFFIX[key]
        t = per_threshold[suffix]
        s1 = t["stable_1_count"]
        s0 = t["stable_0_count"]
        stotal = t["stable_device_count"]

        summary["population_categories_by_threshold"][key] = {
            "all_9_stable_and_same_value": int(
                ((s1 == 9) | (s0 == 9)).sum()
            ),
            "all_9_stable_with_both_values_present": int(
                ((s1 > 0) & (s0 > 0)).sum()
            ),
            "at_least_8_stable": int((stotal >= 8).sum()),
            "at_least_7_stable": int((stotal >= 7).sum()),
        }

    with (region_root / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)

    # Histograms of stable-device counts.
    plt.figure(figsize=(9, 5))
    plt.hist(stable99_device_count, bins=np.arange(-0.5, 10.5, 1), rwidth=0.9)
    plt.xticks(range(10))
    plt.xlabel("Number of devices where bit is ≥99% stable")
    plt.ylabel("Number of bit positions")
    plt.title(f"PUF-{region}: Population Stability Count per Bit")
    plt.tight_layout()
    plt.savefig(region_root / "stable_device_count_distribution_99.png", dpi=160)
    plt.close()

    plt.figure(figsize=(9, 5))
    categories = np.arange(10)
    same_value_counts = []
    both_value_counts = []
    for k in categories:
        same_value_counts.append(
            int(((stable99_1_count == k) | (stable99_0_count == k)).sum())
        )
        both_value_counts.append(
            int(((stable99_1_count + stable99_0_count == k) &
                 (stable99_1_count > 0) &
                 (stable99_0_count > 0)).sum())
        )
    x = np.arange(10)
    width = 0.4
    plt.bar(x - width/2, same_value_counts, width, label="Exact k stable-1 or stable-0 devices")
    plt.bar(x + width/2, both_value_counts, width, label="k stable devices with both values")
    plt.xlabel("Number of devices")
    plt.ylabel("Number of bit positions")
    plt.title(f"PUF-{region}: Population Stable-Value Distribution")
    plt.xticks(x)
    plt.legend()
    plt.tight_layout()
    plt.savefig(region_root / "stable_value_population_distribution_99.png", dpi=160)
    plt.close()

    print(f"[DONE] PUF-{region}: {total_bits:,} bit positions")
    print(f"       All 9 stable + same value (99%): "
          f"{summary['population_categories_99']['all_9_stable_and_same_value']:,}")
    print(f"       All 9 stable + both values present (99%): "
          f"{summary['population_categories_99']['all_9_stable_with_both_values_present']:,}")

    return summary


def main() -> None:
    start = time.time()
    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

    summaries = {}
    for region in REGIONS:
        summaries[region] = analyze_region(region)

    overall = {
        "analysis": "08_Population_Bit_State",
        "elapsed_seconds": time.time() - start,
        "regions": summaries,
    }

    with (RESULTS_ROOT / "overall_summary.json").open("w", encoding="utf-8") as f:
        json.dump(overall, f, indent=4)

    # Combined summary CSV.
    combined_rows = []
    for region, s in summaries.items():
        row = {"region": region}
        row.update(s.get("population_categories_99", {}))
        row["all_9_stable_same_value_100"] = s["exact_100_percent_common_same_value"]
        combined_rows.append(row)

    pd.DataFrame(combined_rows).to_csv(
        RESULTS_ROOT / "overall_summary.csv", index=False
    )

    print("\n" + "=" * 70)
    print("ANALYSIS 08 COMPLETE")
    print("=" * 70)
    print(f"Results: {RESULTS_ROOT}")
    print(f"Time   : {time.time() - start:.2f} seconds")


if __name__ == "__main__":
    main()
