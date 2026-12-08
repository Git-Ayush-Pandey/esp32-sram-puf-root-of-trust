# PUF-A: Device 03 vs Device 09

## Comparison

- Device A: device_03
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 322608.717 bits |
| Median | 322606.000 bits |
| Standard deviation | 216.263 bits |
| Minimum | 321,618 bits |
| Maximum | 323,508 bits |
| 1st percentile | 322120.000 bits |
| 5th percentile | 322256.000 bits |
| 25th percentile | 322461.000 bits |
| 75th percentile | 322755.000 bits |
| 95th percentile | 322970.000 bits |
| 99th percentile | 323117.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.226183627% |
| Median | 49.225769043% |
| Standard deviation | 0.032999132% |
| Minimum | 49.075012207% |
| Maximum | 49.363403320% |
| 1st percentile | 49.151611328% |
| 5th percentile | 49.172363281% |
| 25th percentile | 49.203643799% |
| 75th percentile | 49.248504639% |
| 95th percentile | 49.281311035% |
| 99th percentile | 49.303741455% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
