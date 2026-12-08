# Device 07 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 37290.485 bits |
| Median | 37274.000 bits |
| Standard deviation | 480.512 bits |
| Minimum | 35,598 bits |
| Maximum | 40,205 bits |
| 1st percentile | 36315.000 bits |
| 5th percentile | 36564.000 bits |
| 25th percentile | 36922.000 bits |
| 75th percentile | 37647.000 bits |
| 95th percentile | 38022.000 bits |
| 99th percentile | 38491.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.690076394% |
| Median | 5.687561035% |
| Standard deviation | 0.073320312% |
| Minimum | 5.431823730% |
| Maximum | 6.134796143% |
| 1st percentile | 5.541229248% |
| 5th percentile | 5.579223633% |
| 25th percentile | 5.633850098% |
| 75th percentile | 5.744476318% |
| 95th percentile | 5.801696777% |
| 99th percentile | 5.873260498% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
