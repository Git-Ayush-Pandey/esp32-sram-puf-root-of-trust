# Device 01 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7571.933 bits |
| Median | 7577.000 bits |
| Standard deviation | 123.038 bits |
| Minimum | 7,020 bits |
| Maximum | 8,276 bits |
| 1st percentile | 7289.000 bits |
| 5th percentile | 7366.000 bits |
| 25th percentile | 7489.000 bits |
| 75th percentile | 7655.000 bits |
| 95th percentile | 7760.000 bits |
| 99th percentile | 7857.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.776926357% |
| Median | 5.780792236% |
| Standard deviation | 0.093870512% |
| Minimum | 5.355834961% |
| Maximum | 6.314086914% |
| 1st percentile | 5.561065674% |
| 5th percentile | 5.619812012% |
| 25th percentile | 5.713653564% |
| 75th percentile | 5.840301514% |
| 95th percentile | 5.920410156% |
| 99th percentile | 5.994415283% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
