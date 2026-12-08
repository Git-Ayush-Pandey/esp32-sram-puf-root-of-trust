# Device 02 — 15°C — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 100
- Unique reading pairs: 4,950
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38356.258 bits |
| Median | 38321.000 bits |
| Standard deviation | 384.133 bits |
| Minimum | 37,159 bits |
| Maximum | 40,088 bits |
| 1st percentile | 37527.980 bits |
| 5th percentile | 37795.000 bits |
| 25th percentile | 38078.000 bits |
| 75th percentile | 38628.000 bits |
| 95th percentile | 38987.000 bits |
| 99th percentile | 39396.510 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.852700436% |
| Median | 5.847320557% |
| Standard deviation | 0.058614110% |
| Minimum | 5.670013428% |
| Maximum | 6.116943359% |
| 1st percentile | 5.726315308% |
| 5th percentile | 5.767059326% |
| 25th percentile | 5.810241699% |
| 75th percentile | 5.894165039% |
| 95th percentile | 5.948944092% |
| 99th percentile | 6.011430359% |

### Interpretation

Every unique pair of repeated readings from the same physical ESP32 at this temperature was compared.

A lower intra-device Hamming distance indicates greater repeatability and reliability of the SRAM-PUF response.

This analysis measures reliability, not inter-device uniqueness.
