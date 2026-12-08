# Device 02 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7664.711 bits |
| Median | 7649.000 bits |
| Standard deviation | 146.618 bits |
| Minimum | 7,142 bits |
| Maximum | 8,628 bits |
| 1st percentile | 7379.000 bits |
| 5th percentile | 7452.000 bits |
| 25th percentile | 7561.000 bits |
| 75th percentile | 7756.000 bits |
| 95th percentile | 7923.000 bits |
| 99th percentile | 8057.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.847710757% |
| Median | 5.835723877% |
| Standard deviation | 0.111860348% |
| Minimum | 5.448913574% |
| Maximum | 6.582641602% |
| 1st percentile | 5.629730225% |
| 5th percentile | 5.685424805% |
| 25th percentile | 5.768585205% |
| 75th percentile | 5.917358398% |
| 95th percentile | 6.044769287% |
| 99th percentile | 6.147003174% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
