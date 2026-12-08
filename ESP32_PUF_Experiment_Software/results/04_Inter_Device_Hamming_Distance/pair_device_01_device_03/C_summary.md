# PUF-C: Device 01 vs Device 03

## Comparison

- Device A: device_01
- Device B: device_03
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65030.631 bits |
| Median | 65030.000 bits |
| Standard deviation | 83.826 bits |
| Minimum | 64,644 bits |
| Maximum | 65,437 bits |
| 1st percentile | 64837.000 bits |
| 5th percentile | 64893.000 bits |
| 25th percentile | 64974.000 bits |
| 75th percentile | 65087.000 bits |
| 95th percentile | 65169.000 bits |
| 99th percentile | 65227.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.614433676% |
| Median | 49.613952637% |
| Standard deviation | 0.063953937% |
| Minimum | 49.319458008% |
| Maximum | 49.924468994% |
| 1st percentile | 49.466705322% |
| 5th percentile | 49.509429932% |
| 25th percentile | 49.571228027% |
| 75th percentile | 49.657440186% |
| 95th percentile | 49.720001221% |
| 99th percentile | 49.764251709% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
