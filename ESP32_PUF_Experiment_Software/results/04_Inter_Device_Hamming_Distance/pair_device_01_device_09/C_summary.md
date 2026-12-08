# PUF-C: Device 01 vs Device 09

## Comparison

- Device A: device_01
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65325.577 bits |
| Median | 65325.000 bits |
| Standard deviation | 84.065 bits |
| Minimum | 64,909 bits |
| Maximum | 65,664 bits |
| 1st percentile | 65131.000 bits |
| 5th percentile | 65188.000 bits |
| 25th percentile | 65269.000 bits |
| 75th percentile | 65383.000 bits |
| 95th percentile | 65464.000 bits |
| 99th percentile | 65520.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.839460283% |
| Median | 49.839019775% |
| Standard deviation | 0.064136468% |
| Minimum | 49.521636963% |
| Maximum | 50.097656250% |
| 1st percentile | 49.691009521% |
| 5th percentile | 49.734497070% |
| 25th percentile | 49.796295166% |
| 75th percentile | 49.883270264% |
| 95th percentile | 49.945068359% |
| 99th percentile | 49.987792969% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
