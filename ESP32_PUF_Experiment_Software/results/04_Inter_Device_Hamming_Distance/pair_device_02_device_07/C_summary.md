# PUF-C: Device 02 vs Device 07

## Comparison

- Device A: device_02
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64431.068 bits |
| Median | 64432.000 bits |
| Standard deviation | 84.054 bits |
| Minimum | 64,047 bits |
| Maximum | 64,806 bits |
| 1st percentile | 64233.000 bits |
| 5th percentile | 64291.000 bits |
| 25th percentile | 64375.000 bits |
| 75th percentile | 64488.000 bits |
| 95th percentile | 64568.000 bits |
| 99th percentile | 64624.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.157003416% |
| Median | 49.157714844% |
| Standard deviation | 0.064127824% |
| Minimum | 48.863983154% |
| Maximum | 49.443054199% |
| 1st percentile | 49.005889893% |
| 5th percentile | 49.050140381% |
| 25th percentile | 49.114227295% |
| 75th percentile | 49.200439453% |
| 95th percentile | 49.261474609% |
| 99th percentile | 49.304199219% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
