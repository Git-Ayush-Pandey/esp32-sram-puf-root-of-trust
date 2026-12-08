# PUF-C: Device 01 vs Device 05

## Comparison

- Device A: device_01
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65064.328 bits |
| Median | 65065.000 bits |
| Standard deviation | 85.422 bits |
| Minimum | 64,683 bits |
| Maximum | 65,437 bits |
| 1st percentile | 64862.000 bits |
| 5th percentile | 64922.000 bits |
| 25th percentile | 65007.000 bits |
| 75th percentile | 65123.000 bits |
| 95th percentile | 65203.000 bits |
| 99th percentile | 65257.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.640142905% |
| Median | 49.640655518% |
| Standard deviation | 0.065171651% |
| Minimum | 49.349212646% |
| Maximum | 49.924468994% |
| 1st percentile | 49.485778809% |
| 5th percentile | 49.531555176% |
| 25th percentile | 49.596405029% |
| 75th percentile | 49.684906006% |
| 95th percentile | 49.745941162% |
| 99th percentile | 49.787139893% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
