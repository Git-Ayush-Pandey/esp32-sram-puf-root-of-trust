# PUF-A: Device 01 vs Device 04

## Comparison

- Device A: device_01
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325255.991 bits |
| Median | 325256.000 bits |
| Standard deviation | 190.451 bits |
| Minimum | 324,471 bits |
| Maximum | 326,421 bits |
| 1st percentile | 324817.000 bits |
| 5th percentile | 324943.000 bits |
| 25th percentile | 325127.000 bits |
| 75th percentile | 325384.000 bits |
| 95th percentile | 325568.000 bits |
| 99th percentile | 325702.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.630125612% |
| Median | 49.630126953% |
| Standard deviation | 0.029060538% |
| Minimum | 49.510345459% |
| Maximum | 49.807891846% |
| 1st percentile | 49.563140869% |
| 5th percentile | 49.582366943% |
| 25th percentile | 49.610443115% |
| 75th percentile | 49.649658203% |
| 95th percentile | 49.677734375% |
| 99th percentile | 49.698181152% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
