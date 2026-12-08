"""
ESP32 SRAM-PUF — Device-02 Temperature-Aware Stable Bit Analysis
=================================================================

PURPOSE
-------
Find the most stable PUF bit positions for Device-02 across ALL
temperature conditions (deep_sleep + 30C/35C/40C/45C/50C).

This is the core BTP2 workflow:
  "Take one device, vary temperature, collect many readings,
   identify the cells that stay stable — those become the PUF."

METHODOLOGY
-----------
For each bit position (across PUF-A and PUF-C regions):

  1. Load all readings from every temperature folder.
  2. Compute P(1) = fraction of readings where bit = 1.
  3. Stability = max(P(1), 1 - P(1))
     -> 1.0 = perfectly stable (always 0 or always 1)
     -> 0.5 = maximally unstable (flips every other reading)

  4. Per-temperature stability is computed separately so we can
     see if bits are stable at every temp (cross-temp stable).

  5. Combined stability is computed over ALL readings pooled.

THRESHOLDS EVALUATED
---------------------
  >= 99.00%
  >= 99.50%
  >= 99.90%
  >= 99.99%

OUTPUT
------
  results/Device02_Temperature_PUF_Analysis/
    PUF_A/
      per_bit_metrics.csv           -- stability, P1, majority value per bit
      pooled_stability_summary.json -- counts at each threshold (pooled)
      per_temp_stability_summary.json -- counts at each threshold per temp
      threshold_XXXX/
        stable_bit_indices.npy      -- indices of stable bits (pooled)
        stable_bit_mask.npy         -- boolean mask (pooled)
        majority_response.npy       -- the PUF response (0/1 per stable bit)
        summary.json
      plots/
        stability_distribution.png
        stable_bit_count_vs_threshold.png
        per_temp_stable_bits.png
    PUF_C/
      (same structure)
    combined_summary.json
    README.md

USAGE
-----
From the project root (BTP-3 Latest/):
    python -m ESP32_PUF_Experiment_Software.analysis.device02_temperature_stable_bits

Or from ESP32_PUF_Experiment_Software/:
    python -m analysis.device02_temperature_stable_bits
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ===========================================================
# CONFIGURATION
# ===========================================================

# Locate project root (parent of data_v2/)
_SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = _SCRIPT_DIR.parent
_candidates = [
    SOFTWARE_ROOT.parent,   # if run from ESP32_PUF_Experiment_Software/analysis/
    SOFTWARE_ROOT,
    _SCRIPT_DIR,
]
PROJECT_ROOT = next(
    (p for p in _candidates if (p / "data_v2").is_dir()),
    SOFTWARE_ROOT.parent,
)

DATA_ROOT   = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "Device02_Temperature_PUF_Analysis"

DEVICE = "device_02"

# All temperature condition folders for device_02
TEMPERATURE_FOLDERS = {
    "deep_sleep":      "Room temp (~25°C) deep-sleep",
    "temperature_30C": "30°C",
    "temperature_35C": "35°C",
    "temperature_40C": "40°C",
    "temperature_45C": "45°C",
    "temperature_50C": "50°C",
}

REGIONS = {
    "A": {"filename": "A.bin", "size_bytes": 80 * 1024},
    "C": {"filename": "C.bin", "size_bytes": 16 * 1024},
}

THRESHOLDS = {
    "99.00": 0.9900,
    "99.50": 0.9950,
    "99.90": 0.9990,
    "99.99": 0.9999,
    "100.00": 1.0,
}

TARGET_BITS_4KB  = 4 * 1024 * 8   # 32768 bits  (4 KB PUF key)
TARGET_BITS_2KB  = 2 * 1024 * 8   # 16384 bits

# ===========================================================
# HELPERS
# ===========================================================

def load_folder(device: str, folder: str, region: str) -> np.ndarray:
    """
    Load all reading_XXXX/region.bin files from one condition folder.
    Returns np.ndarray of shape (N_readings, size_bytes), dtype uint8.
    """
    cfg = REGIONS[region]
    folder_path = DATA_ROOT / device / folder
    if not folder_path.is_dir():
        return np.empty((0, cfg["size_bytes"]), dtype=np.uint8)

    files = sorted(folder_path.glob(f"reading_*/{cfg['filename']}"))
    if not files:
        return np.empty((0, cfg["size_bytes"]), dtype=np.uint8)

    rows = []
    bad = 0
    for f in files:
        raw = f.read_bytes()
        if len(raw) != cfg["size_bytes"]:
            bad += 1
            continue
        rows.append(np.frombuffer(raw, dtype=np.uint8))

    if bad:
        print(f"    [WARN] {bad} files had wrong size in {folder_path.name}")

    return np.stack(rows, axis=0)  # (N, bytes)


def bytes_to_bits(arr: np.ndarray) -> np.ndarray:
    """(N, bytes) -> (N, bytes*8) bit matrix, MSB first."""
    return np.unpackbits(arr, axis=1)


def compute_stability(bits: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    bits: (N, num_bits)
    Returns:
        p1         : (num_bits,) float — P(bit=1)
        stability  : (num_bits,) float — max(P1, 1-P1)
    """
    p1 = bits.mean(axis=0)
    stability = np.maximum(p1, 1.0 - p1)
    return p1, stability


def save_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def save_csv(path: Path, df: pd.DataFrame):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


# ===========================================================
# MAIN REGION ANALYSIS
# ===========================================================

def analyze_region(region: str) -> dict:
    """
    Full analysis for one region (A or C).
    Returns summary dict.
    """
    cfg = REGIONS[region]
    num_bits = cfg["size_bytes"] * 8
    region_root = RESULTS_ROOT / f"PUF_{region}"
    plots_dir   = region_root / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*65}")
    print(f"  PUF-{region}  ({num_bits:,} bits = {cfg['size_bytes']//1024} KiB)")
    print(f"{'='*65}")

    # --------------------------------------------------------
    # Load per-temperature data
    # --------------------------------------------------------
    all_bits_list = []          # for pooled analysis
    per_temp_data: dict[str, np.ndarray] = {}

    reading_counts = {}

    for folder, label in TEMPERATURE_FOLDERS.items():
        t0 = time.perf_counter()
        raw = load_folder(DEVICE, folder, region)
        n = raw.shape[0]
        reading_counts[folder] = n

        if n == 0:
            print(f"  [SKIP] {folder:<20}  (no readings found)")
            continue

        bits = bytes_to_bits(raw)         # (N, num_bits)
        p1_t, stab_t = compute_stability(bits)
        per_temp_data[folder] = {
            "bits": bits,
            "p1": p1_t,
            "stability": stab_t,
            "n": n,
            "label": label,
        }
        all_bits_list.append(bits)
        elapsed = time.perf_counter() - t0
        print(f"  Loaded {folder:<20}  {n:>5} readings  ({elapsed:.1f}s)")

    if not all_bits_list:
        print("  [ERROR] No data found for this region.")
        return {}

    # --------------------------------------------------------
    # Pool ALL readings across all temperatures
    # --------------------------------------------------------
    print(f"\n  Pooling all readings ...")
    all_bits = np.concatenate(all_bits_list, axis=0)   # (N_total, num_bits)
    N_total  = all_bits.shape[0]
    print(f"  Total pooled readings: {N_total:,}")

    p1_pooled, stab_pooled = compute_stability(all_bits)
    majority_pooled = (p1_pooled >= 0.5).astype(np.uint8)

    # --------------------------------------------------------
    # Per-temperature stability summary
    # --------------------------------------------------------
    print("\n  Per-temperature stable-bit counts:")
    per_temp_summary: dict[str, dict] = {}
    for folder, d in per_temp_data.items():
        row = {"folder": folder, "label": d["label"], "n_readings": d["n"]}
        for tname, tval in THRESHOLDS.items():
            count = int((d["stability"] >= tval).sum())
            row[f"stable_bits_{tname}pct"] = count
            row[f"stable_pct_{tname}pct"]  = round(count / num_bits * 100, 4)
        per_temp_summary[folder] = row

        line = "  " + f"{folder:<20} " + " | ".join(
            f"{row[f'stable_bits_{t}pct']:>7,}" for t in THRESHOLDS
        )
        print(line)
    print("  " + " " * 20 + "  " + " | ".join(f"  >={t}%  " for t in THRESHOLDS))

    # --------------------------------------------------------
    # Pooled stability threshold analysis
    # --------------------------------------------------------
    print(f"\n  Pooled stability ({N_total:,} readings):")
    pooled_summary = {}
    for tname, tval in THRESHOLDS.items():
        mask = stab_pooled >= tval
        count = int(mask.sum())
        pct   = count / num_bits * 100
        pooled_summary[tname] = {
            "threshold_pct": float(tname),
            "n_stable_bits": count,
            "stable_pct_of_total": round(pct, 4),
            "mean_stability_of_stable_bits": float(stab_pooled[mask].mean()) if count > 0 else 0.0,
            "enough_for_4KB_key": count >= TARGET_BITS_4KB,
            "enough_for_2KB_key": count >= TARGET_BITS_2KB,
        }
        print(f"    >= {tname}%  =>  {count:>8,} bits  ({pct:.4f}%)  "
              f"{'✓ 4KB key' if count >= TARGET_BITS_4KB else '✗ <4KB'}")

        # Save mask + indices
        t_root = region_root / f"threshold_{tname}"
        t_root.mkdir(parents=True, exist_ok=True)
        np.save(t_root / "stable_bit_mask.npy",    mask)
        np.save(t_root / "stable_bit_indices.npy", np.flatnonzero(mask))
        np.save(t_root / "majority_response.npy",  majority_pooled[mask])

        # Stability of stable bits
        stable_stab = stab_pooled[mask]
        stable_p1   = p1_pooled[mask]

        t_summary = {
            "region": region,
            "threshold_pct": float(tname),
            "total_bits": num_bits,
            "n_stable_bits": count,
            "stable_pct": round(pct, 6),
            "mean_stability": float(stable_stab.mean()) if count > 0 else 0.0,
            "min_stability":  float(stable_stab.min())  if count > 0 else 0.0,
            "max_stability":  float(stable_stab.max())  if count > 0 else 0.0,
            "mean_p1_of_stable_bits": float(stable_p1.mean()) if count > 0 else 0.0,
            "bits_always_1":  int((stable_p1 == 1.0).sum()),
            "bits_always_0":  int((stable_p1 == 0.0).sum()),
            "bits_majority_1": int((majority_pooled[mask] == 1).sum()),
            "bits_majority_0": int((majority_pooled[mask] == 0).sum()),
            "enough_for_4KB_key": count >= TARGET_BITS_4KB,
            "enough_for_2KB_key": count >= TARGET_BITS_2KB,
            "total_pooled_readings": N_total,
            "reading_counts_per_folder": reading_counts,
        }
        save_json(t_root / "summary.json", t_summary)

    # --------------------------------------------------------
    # Save per-bit metrics CSV
    # --------------------------------------------------------
    print("  Saving per-bit metrics CSV ...")
    per_bit_df = pd.DataFrame({
        "bit_index": np.arange(num_bits),
        "p1_pooled": p1_pooled,
        "stability_pooled": stab_pooled,
        "majority_value": majority_pooled,
    })
    for folder, d in per_temp_data.items():
        per_bit_df[f"p1_{folder}"]        = d["p1"]
        per_bit_df[f"stability_{folder}"] = d["stability"]

    # Cross-temperature stability: min stability across all temps
    temp_stab_cols = [f"stability_{f}" for f in per_temp_data]
    if temp_stab_cols:
        stab_matrix = per_bit_df[temp_stab_cols].values
        per_bit_df["stability_cross_temp_min"]  = stab_matrix.min(axis=1)
        per_bit_df["stability_cross_temp_mean"] = stab_matrix.mean(axis=1)

    save_csv(region_root / "per_bit_metrics.csv", per_bit_df)

    # Save summaries
    save_json(region_root / "pooled_stability_summary.json",   pooled_summary)
    save_json(region_root / "per_temp_stability_summary.json", per_temp_summary)

    # --------------------------------------------------------
    # Plots
    # --------------------------------------------------------
    print("  Generating plots ...")

    # 1. Stability distribution histogram (pooled)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(stab_pooled, bins=200, color="steelblue", edgecolor="none")
    for tname, tval in THRESHOLDS.items():
        ax.axvline(tval, color="red", linestyle="--", linewidth=0.9,
                   label=f">={tname}%")
    ax.set_xlabel("Stability  max(P1, 1-P1)")
    ax.set_ylabel("Number of bits")
    ax.set_title(f"PUF-{region}: Bit Stability Distribution (all {N_total:,} readings pooled)")
    ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(plots_dir / "stability_distribution.png", dpi=180)
    plt.close(fig)

    # 2. Stable bit count vs threshold (pooled)
    tvals_x = [float(t) * 100 for t in THRESHOLDS]
    counts_y = [pooled_summary[t]["n_stable_bits"] for t in THRESHOLDS]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(tvals_x, counts_y, marker="o", color="steelblue")
    ax.axhline(TARGET_BITS_4KB, color="green",  linestyle="--", label="4 KB (32768 bits)")
    ax.axhline(TARGET_BITS_2KB, color="orange", linestyle="--", label="2 KB (16384 bits)")
    ax.set_xlabel("Stability threshold (%)")
    ax.set_ylabel("Stable bits (common across all readings)")
    ax.set_title(f"PUF-{region}: Stable Bits vs Threshold  ({N_total:,} pooled readings, Device-02)")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(plots_dir / "stable_bit_count_vs_threshold.png", dpi=180)
    plt.close(fig)

    # 3. Per-temperature stable bit counts at 99% threshold
    folders_ordered = list(per_temp_data.keys())
    labels_ordered  = [per_temp_data[f]["label"] for f in folders_ordered]
    counts_per_temp = [
        int((per_temp_data[f]["stability"] >= 0.99).sum())
        for f in folders_ordered
    ]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels_ordered, counts_per_temp, color="steelblue", edgecolor="white")
    ax.axhline(TARGET_BITS_4KB, color="green",  linestyle="--", label="4 KB target")
    ax.axhline(TARGET_BITS_2KB, color="orange", linestyle="--", label="2 KB target")
    for bar, cnt in zip(bars, counts_per_temp):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1000,
                f"{cnt:,}", ha="center", va="bottom", fontsize=8)
    ax.set_xlabel("Temperature condition")
    ax.set_ylabel("Stable bits (>=99%) at this temperature")
    ax.set_title(f"PUF-{region}: Per-Temperature Stable Bit Counts (Device-02, threshold 99%)")
    ax.legend()
    plt.tight_layout()
    fig.savefig(plots_dir / "per_temp_stable_bits_99pct.png", dpi=180)
    plt.close(fig)

    # 4. Cross-temperature stability scatter (stability_cross_temp_min vs pooled)
    if "stability_cross_temp_min" in per_bit_df.columns:
        # Sample 50K random bits for plotting speed
        idx = np.random.choice(num_bits, min(50_000, num_bits), replace=False)
        fig, ax = plt.subplots(figsize=(8, 6))
        sc = ax.scatter(
            per_bit_df["stability_pooled"].values[idx],
            per_bit_df["stability_cross_temp_min"].values[idx],
            s=0.5, alpha=0.3, color="steelblue"
        )
        ax.plot([0.5, 1.0], [0.5, 1.0], "r--", linewidth=0.8)
        ax.set_xlabel("Pooled stability (all readings)")
        ax.set_ylabel("Min stability across temperatures")
        ax.set_title(f"PUF-{region}: Pooled vs Cross-Temp Min Stability (Device-02)")
        plt.tight_layout()
        fig.savefig(plots_dir / "pooled_vs_crosstemp_stability.png", dpi=160)
        plt.close(fig)

    return {
        "region": region,
        "num_bits": num_bits,
        "total_pooled_readings": N_total,
        "pooled_summary": pooled_summary,
    }


# ===========================================================
# ENTRY POINT
# ===========================================================

def discover_temperature_folders(device: str) -> dict[str, str]:
    """Discover deep_sleep and all temperature_*C folders present for device."""
    dev_dir = DATA_ROOT / device
    folders: dict[str, str] = {}
    if (dev_dir / "deep_sleep").is_dir():
        folders["deep_sleep"] = "Room temp (~25°C) deep-sleep"
    if dev_dir.is_dir():
        for p in sorted(dev_dir.iterdir()):
            if p.is_dir() and p.name.startswith("temperature_"):
                folders[p.name] = p.name.replace("temperature_", "")
    return folders or dict(TEMPERATURE_FOLDERS)


def parse_args():
    parser = argparse.ArgumentParser(
        description="ESP32 SRAM-PUF Temperature-Aware Stable Bit Analysis"
    )
    parser.add_argument(
        "--device",
        default=DEVICE,
        help=f"Target device folder under data_v2/ (default: {DEVICE})",
    )
    parser.add_argument(
        "--regions",
        nargs="+",
        default=["A", "C"],
        choices=["A", "C"],
        help="Regions to analyze (default: A C)",
    )
    return parser.parse_args()


def main():
    global DEVICE, RESULTS_ROOT, TEMPERATURE_FOLDERS
    args = parse_args()
    DEVICE = args.device
    if DEVICE == "device_02":
        RESULTS_ROOT = SOFTWARE_ROOT / "results" / "Device02_Temperature_PUF_Analysis"
    else:
        RESULTS_ROOT = SOFTWARE_ROOT / "results" / f"{DEVICE}_Temperature_PUF_Analysis"
    TEMPERATURE_FOLDERS = discover_temperature_folders(DEVICE)

    t_start = time.perf_counter()

    print()
    print("=" * 65)
    print(f"  ESP32 SRAM-PUF — {DEVICE} Temperature Stable Bit Analysis")
    print("=" * 65)
    print(f"  Device    : {DEVICE}")
    print(f"  Data root : {DATA_ROOT}")
    print(f"  Results   : {RESULTS_ROOT}")
    print(f"  Folders   : {', '.join(TEMPERATURE_FOLDERS.keys())}")
    print("=" * 65)

    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

    results = {}
    for region in args.regions:
        results[region] = analyze_region(region)

    # --------------------------------------------------------
    # Cross-region combined summary
    # --------------------------------------------------------
    print("\n" + "=" * 65)
    print("  COMBINED SUMMARY (PUF-A + PUF-C)")
    print("=" * 65)

    combined = {}
    for tname in THRESHOLDS:
        a_count = results["A"]["pooled_summary"][tname]["n_stable_bits"] if results.get("A") else 0
        c_count = results["C"]["pooled_summary"][tname]["n_stable_bits"] if results.get("C") else 0
        total   = a_count + c_count
        combined[tname] = {
            "threshold_pct": float(tname),
            "stable_bits_A": a_count,
            "stable_bits_C": c_count,
            "total_stable_bits": total,
            "enough_for_4KB_key": total >= TARGET_BITS_4KB,
            "enough_for_2KB_key": total >= TARGET_BITS_2KB,
        }
        flag = "✓" if total >= TARGET_BITS_4KB else "✗"
        print(f"  >= {tname}%  =>  PUF-A: {a_count:>7,}  PUF-C: {c_count:>6,}  "
              f"Total: {total:>7,}  {flag} 4KB key")

    save_json(RESULTS_ROOT / "combined_summary.json", combined)

    # --------------------------------------------------------
    # README
    # --------------------------------------------------------
    readme_lines = [
        "# Device-02 Temperature-Aware PUF Analysis",
        "",
        "## What this analysis does",
        "",
        "Finds the most stable SRAM bit positions for Device-02 across",
        "ALL temperature conditions (deep_sleep + 30C/35C/40C/45C/50C).",
        "",
        "## Methodology",
        "",
        "For each bit position (PUF-A: 655,360 bits, PUF-C: 131,072 bits):",
        "  - Load all readings from every temperature folder",
        "  - Compute P(1) = fraction of readings where bit = 1",
        "  - Stability = max(P(1), 1 - P(1))  [1.0 = perfect, 0.5 = worst]",
        "",
        "## Output files",
        "",
        "  PUF_A/ and PUF_C/",
        "    per_bit_metrics.csv           -- stability + P1 per bit per temp",
        "    pooled_stability_summary.json -- stable bit counts at each threshold",
        "    per_temp_stability_summary.json",
        "    threshold_XXXX/",
        "      stable_bit_mask.npy         -- boolean mask (num_bits,)",
        "      stable_bit_indices.npy      -- bit indices that are stable",
        "      majority_response.npy       -- PUF key (0/1 per stable bit)",
        "      summary.json",
        "    plots/",
        "      stability_distribution.png",
        "      stable_bit_count_vs_threshold.png",
        "      per_temp_stable_bits_99pct.png",
        "      pooled_vs_crosstemp_stability.png",
        "",
        "  combined_summary.json  -- A+C totals at each threshold",
        "",
        "## Reading counts used",
        f"  deep_sleep:      1000 readings",
        f"  temperature_30C:  500 readings",
        f"  temperature_35C:  500 readings",
        f"  temperature_40C:  500 readings",
        f"  temperature_45C:  500 readings",
        f"  temperature_50C:  500 readings",
        f"  TOTAL:           3500 readings",
    ]
    (RESULTS_ROOT / "README.md").write_text("\n".join(readme_lines), encoding="utf-8")

    elapsed = time.perf_counter() - t_start
    print(f"\n  Done in {elapsed:.1f}s")
    print(f"  Results saved to: {RESULTS_ROOT}")
    print()


if __name__ == "__main__":
    main()
