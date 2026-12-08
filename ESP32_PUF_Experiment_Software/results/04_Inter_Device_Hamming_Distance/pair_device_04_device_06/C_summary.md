# PUF-C: Device 04 vs Device 06

## Comparison

- Device A: device_04
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65046.879 bits |
| Median | 65047.000 bits |
| Standard deviation | 87.372 bits |
| Minimum | 64,657 bits |
| Maximum | 65,474 bits |
| 1st percentile | 64846.000 bits |
| 5th percentile | 64903.000 bits |
| 25th percentile | 64987.000 bits |
| 75th percentile | 65106.000 bits |
| 95th percentile | 65191.000 bits |
| 99th percentile | 65250.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.626830084% |
| Median | 49.626922607% |
| Standard deviation | 0.066659310% |
| Minimum | 49.329376221% |
| Maximum | 49.952697754% |
| 1st percentile | 49.473571777% |
| 5th percentile | 49.517059326% |
| 25th percentile | 49.581146240% |
| 75th percentile | 49.671936035% |
| 95th percentile | 49.736785889% |
| 99th percentile | 49.781799316% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
