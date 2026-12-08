# PUF-A: Device 03 vs Device 04

## Comparison

- Device A: device_03
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 322914.696 bits |
| Median | 322912.000 bits |
| Standard deviation | 201.223 bits |
| Minimum | 322,022 bits |
| Maximum | 325,147 bits |
| 1st percentile | 322466.000 bits |
| 5th percentile | 322596.000 bits |
| 25th percentile | 322783.000 bits |
| 75th percentile | 323043.000 bits |
| 95th percentile | 323235.000 bits |
| 99th percentile | 323375.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.272872359% |
| Median | 49.272460938% |
| Standard deviation | 0.030704198% |
| Minimum | 49.136657715% |
| Maximum | 49.613494873% |
| 1st percentile | 49.204406738% |
| 5th percentile | 49.224243164% |
| 25th percentile | 49.252777100% |
| 75th percentile | 49.292449951% |
| 95th percentile | 49.321746826% |
| 99th percentile | 49.343109131% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
