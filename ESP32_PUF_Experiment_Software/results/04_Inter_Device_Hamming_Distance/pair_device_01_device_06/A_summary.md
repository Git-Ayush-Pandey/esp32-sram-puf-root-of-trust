# PUF-A: Device 01 vs Device 06

## Comparison

- Device A: device_01
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 326621.885 bits |
| Median | 326621.000 bits |
| Standard deviation | 193.486 bits |
| Minimum | 325,734 bits |
| Maximum | 327,490 bits |
| 1st percentile | 326173.000 bits |
| 5th percentile | 326305.000 bits |
| 25th percentile | 326491.000 bits |
| 75th percentile | 326752.000 bits |
| 95th percentile | 326942.000 bits |
| 99th percentile | 327075.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.838544526% |
| Median | 49.838409424% |
| Standard deviation | 0.029523681% |
| Minimum | 49.703063965% |
| Maximum | 49.971008301% |
| 1st percentile | 49.770050049% |
| 5th percentile | 49.790191650% |
| 25th percentile | 49.818572998% |
| 75th percentile | 49.858398438% |
| 95th percentile | 49.887390137% |
| 99th percentile | 49.907684326% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
