# Device 09 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38476.820 bits |
| Median | 38503.000 bits |
| Standard deviation | 546.118 bits |
| Minimum | 36,488 bits |
| Maximum | 41,634 bits |
| 1st percentile | 37249.000 bits |
| 5th percentile | 37564.000 bits |
| 25th percentile | 38105.000 bits |
| 75th percentile | 38845.000 bits |
| 95th percentile | 39314.000 bits |
| 99th percentile | 39706.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.871096809% |
| Median | 5.875091553% |
| Standard deviation | 0.083330994% |
| Minimum | 5.567626953% |
| Maximum | 6.352844238% |
| 1st percentile | 5.683746338% |
| 5th percentile | 5.731811523% |
| 25th percentile | 5.814361572% |
| 75th percentile | 5.927276611% |
| 95th percentile | 5.998840332% |
| 99th percentile | 6.058654785% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
