# PUF-A: Device 06 vs Device 07

## Comparison

- Device A: device_06
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 324719.473 bits |
| Median | 324719.000 bits |
| Standard deviation | 189.223 bits |
| Minimum | 323,845 bits |
| Maximum | 325,704 bits |
| 1st percentile | 324285.000 bits |
| 5th percentile | 324409.000 bits |
| 25th percentile | 324591.000 bits |
| 75th percentile | 324847.000 bits |
| 95th percentile | 325031.000 bits |
| 99th percentile | 325164.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.548259409% |
| Median | 49.548187256% |
| Standard deviation | 0.028873113% |
| Minimum | 49.414825439% |
| Maximum | 49.698486328% |
| 1st percentile | 49.481964111% |
| 5th percentile | 49.500885010% |
| 25th percentile | 49.528656006% |
| 75th percentile | 49.567718506% |
| 95th percentile | 49.595794678% |
| 99th percentile | 49.616088867% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
