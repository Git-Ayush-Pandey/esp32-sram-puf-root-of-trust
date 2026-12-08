# PUF-C: Device 02 vs Device 06

## Comparison

- Device A: device_02
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64770.592 bits |
| Median | 64770.000 bits |
| Standard deviation | 85.819 bits |
| Minimum | 64,383 bits |
| Maximum | 65,186 bits |
| 1st percentile | 64576.000 bits |
| 5th percentile | 64631.000 bits |
| 25th percentile | 64712.000 bits |
| 75th percentile | 64828.000 bits |
| 95th percentile | 64914.000 bits |
| 99th percentile | 64975.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.416039661% |
| Median | 49.415588379% |
| Standard deviation | 0.065474825% |
| Minimum | 49.120330811% |
| Maximum | 49.732971191% |
| 1st percentile | 49.267578125% |
| 5th percentile | 49.309539795% |
| 25th percentile | 49.371337891% |
| 75th percentile | 49.459838867% |
| 95th percentile | 49.525451660% |
| 99th percentile | 49.571990967% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
