# PUF-C: Device 08 vs Device 09

## Comparison

- Device A: device_08
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65863.415 bits |
| Median | 65864.000 bits |
| Standard deviation | 85.833 bits |
| Minimum | 65,452 bits |
| Maximum | 66,235 bits |
| 1st percentile | 65661.000 bits |
| 5th percentile | 65722.000 bits |
| 25th percentile | 65806.000 bits |
| 75th percentile | 65921.000 bits |
| 95th percentile | 66004.000 bits |
| 99th percentile | 66062.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.249797833% |
| Median | 50.250244141% |
| Standard deviation | 0.065485088% |
| Minimum | 49.935913086% |
| Maximum | 50.533294678% |
| 1st percentile | 50.095367432% |
| 5th percentile | 50.141906738% |
| 25th percentile | 50.205993652% |
| 75th percentile | 50.293731689% |
| 95th percentile | 50.357055664% |
| 99th percentile | 50.401306152% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
