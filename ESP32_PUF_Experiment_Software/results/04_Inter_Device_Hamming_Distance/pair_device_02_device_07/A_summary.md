# PUF-A: Device 02 vs Device 07

## Comparison

- Device A: device_02
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 320942.657 bits |
| Median | 320938.000 bits |
| Standard deviation | 203.448 bits |
| Minimum | 320,088 bits |
| Maximum | 321,982 bits |
| 1st percentile | 320486.000 bits |
| 5th percentile | 320615.000 bits |
| 25th percentile | 320804.000 bits |
| 75th percentile | 321077.000 bits |
| 95th percentile | 321285.000 bits |
| 99th percentile | 321436.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 48.971963117% |
| Median | 48.971252441% |
| Standard deviation | 0.031043699% |
| Minimum | 48.841552734% |
| Maximum | 49.130554199% |
| 1st percentile | 48.902282715% |
| 5th percentile | 48.921966553% |
| 25th percentile | 48.950805664% |
| 75th percentile | 48.992462158% |
| 95th percentile | 49.024200439% |
| 99th percentile | 49.047241211% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
