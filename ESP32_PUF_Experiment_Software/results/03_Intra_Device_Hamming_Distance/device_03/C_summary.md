# Device 03 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7585.398 bits |
| Median | 7595.000 bits |
| Standard deviation | 133.903 bits |
| Minimum | 7,024 bits |
| Maximum | 8,327 bits |
| 1st percentile | 7270.000 bits |
| 5th percentile | 7354.000 bits |
| 25th percentile | 7495.000 bits |
| 75th percentile | 7680.000 bits |
| 95th percentile | 7788.000 bits |
| 99th percentile | 7867.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.787199694% |
| Median | 5.794525146% |
| Standard deviation | 0.102159802% |
| Minimum | 5.358886719% |
| Maximum | 6.352996826% |
| 1st percentile | 5.546569824% |
| 5th percentile | 5.610656738% |
| 25th percentile | 5.718231201% |
| 75th percentile | 5.859375000% |
| 95th percentile | 5.941772461% |
| 99th percentile | 6.002044678% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
