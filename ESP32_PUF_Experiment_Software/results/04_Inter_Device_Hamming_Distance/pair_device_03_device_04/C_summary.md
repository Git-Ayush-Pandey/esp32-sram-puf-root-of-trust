# PUF-C: Device 03 vs Device 04

## Comparison

- Device A: device_03
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64779.136 bits |
| Median | 64779.000 bits |
| Standard deviation | 85.335 bits |
| Minimum | 64,412 bits |
| Maximum | 65,198 bits |
| 1st percentile | 64582.000 bits |
| 5th percentile | 64639.000 bits |
| 25th percentile | 64721.000 bits |
| 75th percentile | 64837.000 bits |
| 95th percentile | 64920.000 bits |
| 99th percentile | 64979.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.422558519% |
| Median | 49.422454834% |
| Standard deviation | 0.065105329% |
| Minimum | 49.142456055% |
| Maximum | 49.742126465% |
| 1st percentile | 49.272155762% |
| 5th percentile | 49.315643311% |
| 25th percentile | 49.378204346% |
| 75th percentile | 49.466705322% |
| 95th percentile | 49.530029297% |
| 99th percentile | 49.575042725% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
