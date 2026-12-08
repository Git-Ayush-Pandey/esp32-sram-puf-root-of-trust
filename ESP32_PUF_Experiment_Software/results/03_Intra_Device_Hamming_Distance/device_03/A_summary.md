# Device 03 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 37482.085 bits |
| Median | 37571.000 bits |
| Standard deviation | 591.645 bits |
| Minimum | 35,220 bits |
| Maximum | 41,126 bits |
| 1st percentile | 36097.000 bits |
| 5th percentile | 36420.000 bits |
| 25th percentile | 37088.000 bits |
| 75th percentile | 37891.000 bits |
| 95th percentile | 38296.000 bits |
| 99th percentile | 38791.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.719312274% |
| Median | 5.732879639% |
| Standard deviation | 0.090277789% |
| Minimum | 5.374145508% |
| Maximum | 6.275329590% |
| 1st percentile | 5.507965088% |
| 5th percentile | 5.557250977% |
| 25th percentile | 5.659179688% |
| 75th percentile | 5.781707764% |
| 95th percentile | 5.843505859% |
| 99th percentile | 5.919036865% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
