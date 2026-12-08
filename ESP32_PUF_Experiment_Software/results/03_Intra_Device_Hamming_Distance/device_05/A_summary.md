# Device 05 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38193.830 bits |
| Median | 38186.000 bits |
| Standard deviation | 409.515 bits |
| Minimum | 36,385 bits |
| Maximum | 40,613 bits |
| 1st percentile | 37252.000 bits |
| 5th percentile | 37533.000 bits |
| 25th percentile | 37912.000 bits |
| 75th percentile | 38480.000 bits |
| 95th percentile | 38848.000 bits |
| 99th percentile | 39132.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.827915954% |
| Median | 5.826721191% |
| Standard deviation | 0.062487085% |
| Minimum | 5.551910400% |
| Maximum | 6.197052002% |
| 1st percentile | 5.684204102% |
| 5th percentile | 5.727081299% |
| 25th percentile | 5.784912109% |
| 75th percentile | 5.871582031% |
| 95th percentile | 5.927734375% |
| 99th percentile | 5.971069336% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
