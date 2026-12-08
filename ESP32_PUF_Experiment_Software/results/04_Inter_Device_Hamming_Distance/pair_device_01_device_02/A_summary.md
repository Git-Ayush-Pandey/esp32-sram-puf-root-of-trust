# PUF-A: Device 01 vs Device 02

## Comparison

- Device A: device_01
- Device B: device_02
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 324835.251 bits |
| Median | 324834.000 bits |
| Standard deviation | 198.356 bits |
| Minimum | 323,969 bits |
| Maximum | 325,987 bits |
| 1st percentile | 324381.000 bits |
| 5th percentile | 324511.000 bits |
| 25th percentile | 324701.000 bits |
| 75th percentile | 324968.000 bits |
| 95th percentile | 325162.000 bits |
| 99th percentile | 325303.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.565925724% |
| Median | 49.565734863% |
| Standard deviation | 0.030266724% |
| Minimum | 49.433746338% |
| Maximum | 49.741668701% |
| 1st percentile | 49.496612549% |
| 5th percentile | 49.516448975% |
| 25th percentile | 49.545440674% |
| 75th percentile | 49.586181641% |
| 95th percentile | 49.615783691% |
| 99th percentile | 49.637298584% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
