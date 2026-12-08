# PUF-A: Device 04 vs Device 09

## Comparison

- Device A: device_04
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323998.496 bits |
| Median | 323996.000 bits |
| Standard deviation | 202.763 bits |
| Minimum | 323,095 bits |
| Maximum | 325,420 bits |
| 1st percentile | 323538.000 bits |
| 5th percentile | 323671.000 bits |
| 25th percentile | 323861.000 bits |
| 75th percentile | 324133.000 bits |
| 95th percentile | 324333.000 bits |
| 99th percentile | 324474.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.438247120% |
| Median | 49.437866211% |
| Standard deviation | 0.030939196% |
| Minimum | 49.300384521% |
| Maximum | 49.655151367% |
| 1st percentile | 49.367980957% |
| 5th percentile | 49.388275146% |
| 25th percentile | 49.417266846% |
| 75th percentile | 49.458770752% |
| 95th percentile | 49.489288330% |
| 99th percentile | 49.510803223% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
