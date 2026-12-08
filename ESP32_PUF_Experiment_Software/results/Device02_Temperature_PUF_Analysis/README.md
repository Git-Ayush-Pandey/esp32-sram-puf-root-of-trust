# Device-02 Temperature-Aware PUF Analysis

## What this analysis does

This run also includes a **100 % stability** threshold, which reports the count of bits that never flipped across all 3 500 readings. Because 3 500 × 0.9999 ≈ 3 500, the 100 % count matches the 99.99 % count.


Finds the most stable SRAM bit positions for Device-02 across
ALL temperature conditions (deep_sleep + 30C/35C/40C/45C/50C).

## Methodology

For each bit position (PUF-A: 655,360 bits, PUF-C: 131,072 bits):
  - Load all readings from every temperature folder
  - Compute P(1) = fraction of readings where bit = 1
  - Stability = max(P(1), 1 - P(1))  [1.0 = perfect, 0.5 = worst]

## Output files

  PUF_A/ and PUF_C/
    per_bit_metrics.csv           -- stability + P1 per bit per temp
    pooled_stability_summary.json -- stable bit counts at each threshold
    per_temp_stability_summary.json
    threshold_XXXX/
      stable_bit_mask.npy         -- boolean mask (num_bits,)
      stable_bit_indices.npy      -- bit indices that are stable
      majority_response.npy       -- PUF key (0/1 per stable bit)
      summary.json
    plots/
      stability_distribution.png
      stable_bit_count_vs_threshold.png
      per_temp_stable_bits_99pct.png
      pooled_vs_crosstemp_stability.png

  combined_summary.json  -- A+C totals at each threshold

## Reading counts used
  deep_sleep:      1000 readings
  temperature_30C:  500 readings
  temperature_35C:  500 readings
  temperature_40C:  500 readings
  temperature_45C:  500 readings
  temperature_50C:  500 readings
  TOTAL:           3500 readings