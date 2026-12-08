# PUF-A: Device 02 vs Device 05

## Comparison

- Device A: device_02
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 322249.564 bits |
| Median | 322250.000 bits |
| Standard deviation | 197.754 bits |
| Minimum | 321,341 bits |
| Maximum | 323,124 bits |
| 1st percentile | 321790.000 bits |
| 5th percentile | 321924.000 bits |
| 25th percentile | 322116.000 bits |
| 75th percentile | 322382.000 bits |
| 95th percentile | 322575.000 bits |
| 99th percentile | 322713.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.171381177% |
| Median | 49.171447754% |
| Standard deviation | 0.030174925% |
| Minimum | 49.032745361% |
| Maximum | 49.304809570% |
| 1st percentile | 49.101257324% |
| 5th percentile | 49.121704102% |
| 25th percentile | 49.151000977% |
| 75th percentile | 49.191589355% |
| 95th percentile | 49.221038818% |
| 99th percentile | 49.242095947% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
