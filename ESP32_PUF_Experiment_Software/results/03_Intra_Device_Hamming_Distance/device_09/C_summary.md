# Device 09 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7633.101 bits |
| Median | 7636.000 bits |
| Standard deviation | 125.852 bits |
| Minimum | 7,104 bits |
| Maximum | 8,371 bits |
| 1st percentile | 7344.000 bits |
| 5th percentile | 7423.000 bits |
| 25th percentile | 7547.000 bits |
| 75th percentile | 7720.000 bits |
| 95th percentile | 7831.000 bits |
| 99th percentile | 7915.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.823593874% |
| Median | 5.825805664% |
| Standard deviation | 0.096017447% |
| Minimum | 5.419921875% |
| Maximum | 6.386566162% |
| 1st percentile | 5.603027344% |
| 5th percentile | 5.663299561% |
| 25th percentile | 5.757904053% |
| 75th percentile | 5.889892578% |
| 95th percentile | 5.974578857% |
| 99th percentile | 6.038665771% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
