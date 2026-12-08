# PUF-A: Device 02 vs Device 04

## Comparison

- Device A: device_02
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 322771.110 bits |
| Median | 322769.000 bits |
| Standard deviation | 200.872 bits |
| Minimum | 321,857 bits |
| Maximum | 324,897 bits |
| 1st percentile | 322322.000 bits |
| 5th percentile | 322452.000 bits |
| 25th percentile | 322638.000 bits |
| 75th percentile | 322901.000 bits |
| 95th percentile | 323091.000 bits |
| 99th percentile | 323229.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.250962758% |
| Median | 49.250640869% |
| Standard deviation | 0.030650688% |
| Minimum | 49.111480713% |
| Maximum | 49.575347900% |
| 1st percentile | 49.182434082% |
| 5th percentile | 49.202270508% |
| 25th percentile | 49.230651855% |
| 75th percentile | 49.270782471% |
| 95th percentile | 49.299774170% |
| 99th percentile | 49.320831299% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
