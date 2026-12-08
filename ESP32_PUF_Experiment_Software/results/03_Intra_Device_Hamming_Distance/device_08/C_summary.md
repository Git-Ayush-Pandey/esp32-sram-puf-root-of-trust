# Device 08 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7647.736 bits |
| Median | 7639.000 bits |
| Standard deviation | 118.658 bits |
| Minimum | 7,167 bits |
| Maximum | 8,275 bits |
| 1st percentile | 7401.000 bits |
| 5th percentile | 7469.000 bits |
| 25th percentile | 7567.000 bits |
| 75th percentile | 7717.000 bits |
| 95th percentile | 7862.000 bits |
| 99th percentile | 7978.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.834759407% |
| Median | 5.828094482% |
| Standard deviation | 0.090528586% |
| Minimum | 5.467987061% |
| Maximum | 6.313323975% |
| 1st percentile | 5.646514893% |
| 5th percentile | 5.698394775% |
| 25th percentile | 5.773162842% |
| 75th percentile | 5.887603760% |
| 95th percentile | 5.998229980% |
| 99th percentile | 6.086730957% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
