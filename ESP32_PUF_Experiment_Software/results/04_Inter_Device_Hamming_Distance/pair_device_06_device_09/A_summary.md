# PUF-A: Device 06 vs Device 09

## Comparison

- Device A: device_06
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325016.510 bits |
| Median | 325019.000 bits |
| Standard deviation | 195.115 bits |
| Minimum | 324,057 bits |
| Maximum | 325,937 bits |
| 1st percentile | 324554.000 bits |
| 5th percentile | 324692.000 bits |
| 25th percentile | 324886.000 bits |
| 75th percentile | 325149.000 bits |
| 95th percentile | 325334.000 bits |
| 99th percentile | 325460.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.593583671% |
| Median | 49.593963623% |
| Standard deviation | 0.029772162% |
| Minimum | 49.447174072% |
| Maximum | 49.734039307% |
| 1st percentile | 49.523010254% |
| 5th percentile | 49.544067383% |
| 25th percentile | 49.573669434% |
| 75th percentile | 49.613800049% |
| 95th percentile | 49.642028809% |
| 99th percentile | 49.661254883% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
