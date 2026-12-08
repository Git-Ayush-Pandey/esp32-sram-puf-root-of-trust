# PUF-A: Device 01 vs Device 05

## Comparison

- Device A: device_01
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325564.350 bits |
| Median | 325562.000 bits |
| Standard deviation | 187.078 bits |
| Minimum | 324,758 bits |
| Maximum | 326,445 bits |
| 1st percentile | 325136.000 bits |
| 5th percentile | 325260.000 bits |
| 25th percentile | 325438.000 bits |
| 75th percentile | 325690.000 bits |
| 95th percentile | 325876.000 bits |
| 99th percentile | 326008.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.677177417% |
| Median | 49.676818848% |
| Standard deviation | 0.028545863% |
| Minimum | 49.554138184% |
| Maximum | 49.811553955% |
| 1st percentile | 49.611816406% |
| 5th percentile | 49.630737305% |
| 25th percentile | 49.657897949% |
| 75th percentile | 49.696350098% |
| 95th percentile | 49.724731445% |
| 99th percentile | 49.744873047% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
