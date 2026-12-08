from __future__ import annotations

import argparse
from pathlib import Path
import sys

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

import matplotlib.pyplot as plt
import numpy as np

from analysis.analyze_puf import load_real_readings, hd_bits
from common.config import DATA_ROOT


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=DATA_ROOT)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "results" / "plots")
    args = p.parse_args()

    readings = load_real_readings(args.data)
    if not readings:
        print("No verified experimental PUF data found. No plots generated.")
        return 0

    args.out.mkdir(parents=True, exist_ok=True)

    # Minimal first physical-data plot: distribution of same-device HD for region A.
    values = []
    by_device = {}
    for r in readings:
        by_device.setdefault(r["device"], []).append(r["A"])

    for samples in by_device.values():
        if len(samples) < 2:
            continue
        ref = samples[0]
        values.extend(hd_bits(ref, s) / (len(ref) * 8) * 100 for s in samples[1:])

    if not values:
        print("Not enough repeated readings to plot intra-device HD yet.")
        return 0

    plt.figure(figsize=(8, 5))
    plt.hist(values, bins=20)
    plt.xlabel("Normalized Hamming distance (%)")
    plt.ylabel("Count")
    plt.title("PUF-A Intra-Device Hamming Distance")
    plt.tight_layout()
    plt.savefig(args.out / "intra_device_hd_region_A.png", dpi=200)
    plt.close()
    print(f"Saved {args.out / 'intra_device_hd_region_A.png'}")
    return 0


if __name__ == "__main__":
    main()
