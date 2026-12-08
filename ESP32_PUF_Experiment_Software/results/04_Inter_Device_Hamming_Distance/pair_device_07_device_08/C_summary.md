# PUF-C: Device 07 vs Device 08

## Comparison

- Device A: device_07
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65223.747 bits |
| Median | 65223.000 bits |
| Standard deviation | 85.276 bits |
| Minimum | 64,826 bits |
| Maximum | 65,627 bits |
| 1st percentile | 65025.000 bits |
| 5th percentile | 65084.000 bits |
| 25th percentile | 65166.000 bits |
| 75th percentile | 65282.000 bits |
| 95th percentile | 65365.000 bits |
| 99th percentile | 65421.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.761770224% |
| Median | 49.761199951% |
| Standard deviation | 0.065060154% |
| Minimum | 49.458312988% |
| Maximum | 50.069427490% |
| 1st percentile | 49.610137939% |
| 5th percentile | 49.655151367% |
| 25th percentile | 49.717712402% |
| 75th percentile | 49.806213379% |
| 95th percentile | 49.869537354% |
| 99th percentile | 49.912261963% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
