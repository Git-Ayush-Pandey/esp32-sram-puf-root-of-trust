# Device 02 — 15°C — PUF-C
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 100
- Unique reading pairs: 4,950
- Region size: 16,384 bytes
- Region size: 131,072 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 7734.666 bits |
| Median | 7732.000 bits |
| Standard deviation | 100.074 bits |
| Minimum | 7,398 bits |
| Maximum | 8,188 bits |
| 1st percentile | 7514.000 bits |
| 5th percentile | 7573.000 bits |
| 25th percentile | 7668.000 bits |
| 75th percentile | 7801.000 bits |
| 95th percentile | 7903.000 bits |
| 99th percentile | 7980.020 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.901081894% |
| Median | 5.899047852% |
| Standard deviation | 0.076350513% |
| Minimum | 5.644226074% |
| Maximum | 6.246948242% |
| 1st percentile | 5.732727051% |
| 5th percentile | 5.777740479% |
| 25th percentile | 5.850219727% |
| 75th percentile | 5.951690674% |
| 95th percentile | 6.029510498% |
| 99th percentile | 6.088272095% |

### Interpretation

Every unique pair of repeated readings from the same physical ESP32 at this temperature was compared.

A lower intra-device Hamming distance indicates greater repeatability and reliability of the SRAM-PUF response.

This analysis measures reliability, not inter-device uniqueness.
