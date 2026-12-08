# Device 06 — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7953.484 bits |
| Median | 7943.000 bits |
| Standard deviation | 147.564 bits |
| Minimum | 7,276 bits |
| Maximum | 9,808 bits |
| 1st percentile | 7653.000 bits |
| 5th percentile | 7733.000 bits |
| 25th percentile | 7855.000 bits |
| 75th percentile | 8035.000 bits |
| 95th percentile | 8220.000 bits |
| 99th percentile | 8365.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 6.068026901% |
| Median | 6.060028076% |
| Standard deviation | 0.112582341% |
| Minimum | 5.551147461% |
| Maximum | 7.482910156% |
| 1st percentile | 5.838775635% |
| 5th percentile | 5.899810791% |
| 25th percentile | 5.992889404% |
| 75th percentile | 6.130218506% |
| 95th percentile | 6.271362305% |
| 99th percentile | 6.381988525% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
