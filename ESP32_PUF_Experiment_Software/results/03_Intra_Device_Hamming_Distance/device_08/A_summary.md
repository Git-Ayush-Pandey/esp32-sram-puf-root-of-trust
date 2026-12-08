# Device 08 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38606.948 bits |
| Median | 38548.000 bits |
| Standard deviation | 515.492 bits |
| Minimum | 36,803 bits |
| Maximum | 41,692 bits |
| 1st percentile | 37591.000 bits |
| 5th percentile | 37874.000 bits |
| 25th percentile | 38264.000 bits |
| 75th percentile | 38878.000 bits |
| 95th percentile | 39616.000 bits |
| 99th percentile | 40141.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.890952804% |
| Median | 5.881958008% |
| Standard deviation | 0.078657883% |
| Minimum | 5.615692139% |
| Maximum | 6.361694336% |
| 1st percentile | 5.735931396% |
| 5th percentile | 5.779113770% |
| 25th percentile | 5.838623047% |
| 75th percentile | 5.932312012% |
| 95th percentile | 6.044921875% |
| 99th percentile | 6.125030518% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
