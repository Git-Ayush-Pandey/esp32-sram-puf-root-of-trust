# Device 06 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 39547.251 bits |
| Median | 39488.000 bits |
| Standard deviation | 725.913 bits |
| Minimum | 36,816 bits |
| Maximum | 49,823 bits |
| 1st percentile | 38198.000 bits |
| 5th percentile | 38541.000 bits |
| 25th percentile | 39069.000 bits |
| 75th percentile | 39865.000 bits |
| 95th percentile | 41015.000 bits |
| 99th percentile | 41774.010 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 6.034431668% |
| Median | 6.025390625% |
| Standard deviation | 0.110765548% |
| Minimum | 5.617675781% |
| Maximum | 7.602386475% |
| 1st percentile | 5.828552246% |
| 5th percentile | 5.880889893% |
| 25th percentile | 5.961456299% |
| 75th percentile | 6.082916260% |
| 95th percentile | 6.258392334% |
| 99th percentile | 6.374208069% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
