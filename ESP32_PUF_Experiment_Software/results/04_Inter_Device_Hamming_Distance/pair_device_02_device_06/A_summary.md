# PUF-A: Device 02 vs Device 06

## Comparison

- Device A: device_02
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323802.595 bits |
| Median | 323804.000 bits |
| Standard deviation | 192.105 bits |
| Minimum | 322,907 bits |
| Maximum | 324,652 bits |
| 1st percentile | 323347.000 bits |
| 5th percentile | 323483.000 bits |
| 25th percentile | 323675.000 bits |
| 75th percentile | 323933.000 bits |
| 95th percentile | 324116.000 bits |
| 99th percentile | 324243.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.408354912% |
| Median | 49.408569336% |
| Standard deviation | 0.029312926% |
| Minimum | 49.271697998% |
| Maximum | 49.537963867% |
| 1st percentile | 49.338836670% |
| 5th percentile | 49.359588623% |
| 25th percentile | 49.388885498% |
| 75th percentile | 49.428253174% |
| 95th percentile | 49.456176758% |
| 99th percentile | 49.475555420% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
