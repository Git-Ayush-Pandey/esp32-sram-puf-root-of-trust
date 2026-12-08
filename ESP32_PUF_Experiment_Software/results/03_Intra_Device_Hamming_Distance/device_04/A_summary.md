# Device 04 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38450.879 bits |
| Median | 38629.000 bits |
| Standard deviation | 1677.019 bits |
| Minimum | 35,446 bits |
| Maximum | 71,192 bits |
| 1st percentile | 36564.000 bits |
| 5th percentile | 36967.000 bits |
| 25th percentile | 37572.000 bits |
| 75th percentile | 39117.000 bits |
| 95th percentile | 39660.000 bits |
| 99th percentile | 40538.010 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.867138495% |
| Median | 5.894317627% |
| Standard deviation | 0.255892806% |
| Minimum | 5.408630371% |
| Maximum | 10.863037109% |
| 1st percentile | 5.579223633% |
| 5th percentile | 5.640716553% |
| 25th percentile | 5.733032227% |
| 75th percentile | 5.968780518% |
| 95th percentile | 6.051635742% |
| 99th percentile | 6.185609436% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
