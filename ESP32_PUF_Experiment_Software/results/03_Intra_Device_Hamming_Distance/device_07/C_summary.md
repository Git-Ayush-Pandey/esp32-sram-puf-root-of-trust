# Device 07 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7490.718 bits |
| Median | 7486.000 bits |
| Standard deviation | 123.171 bits |
| Minimum | 7,032 bits |
| Maximum | 8,105 bits |
| 1st percentile | 7234.000 bits |
| 5th percentile | 7299.000 bits |
| 25th percentile | 7400.000 bits |
| 75th percentile | 7578.000 bits |
| 95th percentile | 7694.000 bits |
| 99th percentile | 7783.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.714963984% |
| Median | 5.711364746% |
| Standard deviation | 0.093971672% |
| Minimum | 5.364990234% |
| Maximum | 6.183624268% |
| 1st percentile | 5.519104004% |
| 5th percentile | 5.568695068% |
| 25th percentile | 5.645751953% |
| 75th percentile | 5.781555176% |
| 95th percentile | 5.870056152% |
| 99th percentile | 5.937957764% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
