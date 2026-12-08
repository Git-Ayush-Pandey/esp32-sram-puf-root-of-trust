# Device 04 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7688.755 bits |
| Median | 7705.000 bits |
| Standard deviation | 250.230 bits |
| Minimum | 7,029 bits |
| Maximum | 11,784 bits |
| 1st percentile | 7294.000 bits |
| 5th percentile | 7382.000 bits |
| 25th percentile | 7527.000 bits |
| 75th percentile | 7827.000 bits |
| 95th percentile | 7955.000 bits |
| 99th percentile | 8104.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.866054278% |
| Median | 5.878448486% |
| Standard deviation | 0.190910007% |
| Minimum | 5.362701416% |
| Maximum | 8.990478516% |
| 1st percentile | 5.564880371% |
| 5th percentile | 5.632019043% |
| 25th percentile | 5.742645264% |
| 75th percentile | 5.971527100% |
| 95th percentile | 6.069183350% |
| 99th percentile | 6.182861328% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
