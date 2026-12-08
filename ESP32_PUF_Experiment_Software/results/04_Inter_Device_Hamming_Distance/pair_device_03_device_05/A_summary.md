# PUF-A: Device 03 vs Device 05

## Comparison

- Device A: device_03
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 321765.620 bits |
| Median | 321767.000 bits |
| Standard deviation | 198.401 bits |
| Minimum | 320,934 bits |
| Maximum | 322,681 bits |
| 1st percentile | 321301.000 bits |
| 5th percentile | 321436.000 bits |
| 25th percentile | 321632.000 bits |
| 75th percentile | 321900.000 bits |
| 95th percentile | 322090.000 bits |
| 99th percentile | 322224.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.097537285% |
| Median | 49.097747803% |
| Standard deviation | 0.030273588% |
| Minimum | 48.970642090% |
| Maximum | 49.237213135% |
| 1st percentile | 49.026641846% |
| 5th percentile | 49.047241211% |
| 25th percentile | 49.077148438% |
| 75th percentile | 49.118041992% |
| 95th percentile | 49.147033691% |
| 99th percentile | 49.167480469% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
