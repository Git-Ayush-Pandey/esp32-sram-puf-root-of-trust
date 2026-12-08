# Device 01 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38444.836 bits |
| Median | 38490.000 bits |
| Standard deviation | 515.074 bits |
| Minimum | 36,444 bits |
| Maximum | 41,883 bits |
| 1st percentile | 37250.000 bits |
| 5th percentile | 37577.000 bits |
| 25th percentile | 38113.000 bits |
| 75th percentile | 38769.000 bits |
| 95th percentile | 39186.000 bits |
| 99th percentile | 39750.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.866216415% |
| Median | 5.873107910% |
| Standard deviation | 0.078594003% |
| Minimum | 5.560913086% |
| Maximum | 6.390838623% |
| 1st percentile | 5.683898926% |
| 5th percentile | 5.733795166% |
| 25th percentile | 5.815582275% |
| 75th percentile | 5.915679932% |
| 95th percentile | 5.979309082% |
| 99th percentile | 6.065368652% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
