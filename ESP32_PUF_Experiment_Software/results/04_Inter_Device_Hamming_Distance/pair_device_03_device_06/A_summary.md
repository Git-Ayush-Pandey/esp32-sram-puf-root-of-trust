# PUF-A: Device 03 vs Device 06

## Comparison

- Device A: device_03
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323829.411 bits |
| Median | 323829.000 bits |
| Standard deviation | 189.161 bits |
| Minimum | 322,782 bits |
| Maximum | 324,672 bits |
| 1st percentile | 323385.000 bits |
| 5th percentile | 323519.000 bits |
| 25th percentile | 323703.000 bits |
| 75th percentile | 323956.000 bits |
| 95th percentile | 324140.000 bits |
| 99th percentile | 324270.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.412446786% |
| Median | 49.412384033% |
| Standard deviation | 0.028863647% |
| Minimum | 49.252624512% |
| Maximum | 49.541015625% |
| 1st percentile | 49.344635010% |
| 5th percentile | 49.365081787% |
| 25th percentile | 49.393157959% |
| 75th percentile | 49.431762695% |
| 95th percentile | 49.459838867% |
| 99th percentile | 49.479675293% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
