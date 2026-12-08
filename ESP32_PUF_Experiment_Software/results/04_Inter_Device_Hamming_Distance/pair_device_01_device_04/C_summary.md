# PUF-C: Device 01 vs Device 04

## Comparison

- Device A: device_01
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65295.311 bits |
| Median | 65295.000 bits |
| Standard deviation | 85.253 bits |
| Minimum | 64,907 bits |
| Maximum | 65,679 bits |
| 1st percentile | 65099.000 bits |
| 5th percentile | 65156.000 bits |
| 25th percentile | 65237.000 bits |
| 75th percentile | 65353.000 bits |
| 95th percentile | 65437.000 bits |
| 99th percentile | 65495.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.816369016% |
| Median | 49.816131592% |
| Standard deviation | 0.065042987% |
| Minimum | 49.520111084% |
| Maximum | 50.109100342% |
| 1st percentile | 49.666595459% |
| 5th percentile | 49.710083008% |
| 25th percentile | 49.771881104% |
| 75th percentile | 49.860382080% |
| 95th percentile | 49.924468994% |
| 99th percentile | 49.968719482% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
