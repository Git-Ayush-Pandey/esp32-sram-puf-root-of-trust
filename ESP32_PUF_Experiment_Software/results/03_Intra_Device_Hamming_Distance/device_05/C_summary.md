# Device 05 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7630.872 bits |
| Median | 7630.000 bits |
| Standard deviation | 104.146 bits |
| Minimum | 7,156 bits |
| Maximum | 8,217 bits |
| 1st percentile | 7393.000 bits |
| 5th percentile | 7462.000 bits |
| 25th percentile | 7560.000 bits |
| 75th percentile | 7701.000 bits |
| 95th percentile | 7802.000 bits |
| 99th percentile | 7879.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.821893639% |
| Median | 5.821228027% |
| Standard deviation | 0.079456810% |
| Minimum | 5.459594727% |
| Maximum | 6.269073486% |
| 1st percentile | 5.640411377% |
| 5th percentile | 5.693054199% |
| 25th percentile | 5.767822266% |
| 75th percentile | 5.875396729% |
| 95th percentile | 5.952453613% |
| 99th percentile | 6.011199951% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
