# PUF-A: Device 04 vs Device 07

## Comparison

- Device A: device_04
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323567.664 bits |
| Median | 323567.000 bits |
| Standard deviation | 197.060 bits |
| Minimum | 322,714 bits |
| Maximum | 325,322 bits |
| 1st percentile | 323117.000 bits |
| 5th percentile | 323248.000 bits |
| 25th percentile | 323436.000 bits |
| 75th percentile | 323698.000 bits |
| 95th percentile | 323885.000 bits |
| 99th percentile | 324020.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.372507255% |
| Median | 49.372406006% |
| Standard deviation | 0.030068940% |
| Minimum | 49.242248535% |
| Maximum | 49.640197754% |
| 1st percentile | 49.303741455% |
| 5th percentile | 49.323730469% |
| 25th percentile | 49.352416992% |
| 75th percentile | 49.392395020% |
| 95th percentile | 49.420928955% |
| 99th percentile | 49.441528320% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
