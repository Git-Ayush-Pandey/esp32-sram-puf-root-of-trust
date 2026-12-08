# PUF-A: Device 02 vs Device 09

## Comparison

- Device A: device_02
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 321133.768 bits |
| Median | 321133.000 bits |
| Standard deviation | 219.286 bits |
| Minimum | 320,181 bits |
| Maximum | 322,126 bits |
| 1st percentile | 320628.000 bits |
| 5th percentile | 320774.000 bits |
| 25th percentile | 320985.000 bits |
| 75th percentile | 321282.000 bits |
| 95th percentile | 321496.000 bits |
| 99th percentile | 321645.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.001124277% |
| Median | 49.001007080% |
| Standard deviation | 0.033460334% |
| Minimum | 48.855743408% |
| Maximum | 49.152526855% |
| 1st percentile | 48.923950195% |
| 5th percentile | 48.946228027% |
| 25th percentile | 48.978424072% |
| 75th percentile | 49.023742676% |
| 95th percentile | 49.056396484% |
| 99th percentile | 49.079132080% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
