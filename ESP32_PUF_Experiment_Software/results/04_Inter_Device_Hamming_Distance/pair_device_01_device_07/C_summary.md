# PUF-C: Device 01 vs Device 07

## Comparison

- Device A: device_01
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65087.092 bits |
| Median | 65088.000 bits |
| Standard deviation | 84.178 bits |
| Minimum | 64,694 bits |
| Maximum | 65,477 bits |
| 1st percentile | 64890.000 bits |
| 5th percentile | 64948.000 bits |
| 25th percentile | 65031.000 bits |
| 75th percentile | 65144.000 bits |
| 95th percentile | 65225.000 bits |
| 99th percentile | 65283.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.657510283% |
| Median | 49.658203125% |
| Standard deviation | 0.064222399% |
| Minimum | 49.357604980% |
| Maximum | 49.954986572% |
| 1st percentile | 49.507141113% |
| 5th percentile | 49.551391602% |
| 25th percentile | 49.614715576% |
| 75th percentile | 49.700927734% |
| 95th percentile | 49.762725830% |
| 99th percentile | 49.806976318% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
