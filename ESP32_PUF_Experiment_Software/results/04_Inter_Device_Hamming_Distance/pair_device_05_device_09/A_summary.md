# PUF-A: Device 05 vs Device 09

## Comparison

- Device A: device_05
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323453.709 bits |
| Median | 323455.000 bits |
| Standard deviation | 204.108 bits |
| Minimum | 322,540 bits |
| Maximum | 324,323 bits |
| 1st percentile | 322974.000 bits |
| 5th percentile | 323116.000 bits |
| 25th percentile | 323317.000 bits |
| 75th percentile | 323591.000 bits |
| 95th percentile | 323789.000 bits |
| 99th percentile | 323927.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.355119172% |
| Median | 49.355316162% |
| Standard deviation | 0.031144349% |
| Minimum | 49.215698242% |
| Maximum | 49.487762451% |
| 1st percentile | 49.281921387% |
| 5th percentile | 49.303588867% |
| 25th percentile | 49.334259033% |
| 75th percentile | 49.376068115% |
| 95th percentile | 49.406280518% |
| 99th percentile | 49.427337646% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
