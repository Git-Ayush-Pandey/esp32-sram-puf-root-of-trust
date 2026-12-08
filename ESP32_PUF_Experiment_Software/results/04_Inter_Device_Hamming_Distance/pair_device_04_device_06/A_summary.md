# PUF-A: Device 04 vs Device 06

## Comparison

- Device A: device_04
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325608.842 bits |
| Median | 325607.000 bits |
| Standard deviation | 196.039 bits |
| Minimum | 324,781 bits |
| Maximum | 326,842 bits |
| 1st percentile | 325165.000 bits |
| 5th percentile | 325290.000 bits |
| 25th percentile | 325476.000 bits |
| 75th percentile | 325739.000 bits |
| 95th percentile | 325933.000 bits |
| 99th percentile | 326075.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.683966389% |
| Median | 49.683685303% |
| Standard deviation | 0.029913113% |
| Minimum | 49.557647705% |
| Maximum | 49.872131348% |
| 1st percentile | 49.616241455% |
| 5th percentile | 49.635314941% |
| 25th percentile | 49.663696289% |
| 75th percentile | 49.703826904% |
| 95th percentile | 49.733428955% |
| 99th percentile | 49.755096436% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
