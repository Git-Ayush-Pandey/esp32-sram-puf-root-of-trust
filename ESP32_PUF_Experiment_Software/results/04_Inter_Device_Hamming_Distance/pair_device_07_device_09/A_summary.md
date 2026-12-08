# PUF-A: Device 07 vs Device 09

## Comparison

- Device A: device_07
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323721.204 bits |
| Median | 323720.000 bits |
| Standard deviation | 200.458 bits |
| Minimum | 322,813 bits |
| Maximum | 324,612 bits |
| 1st percentile | 323263.000 bits |
| 5th percentile | 323394.000 bits |
| 25th percentile | 323584.000 bits |
| 75th percentile | 323856.000 bits |
| 95th percentile | 324053.000 bits |
| 99th percentile | 324191.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.395935670% |
| Median | 49.395751953% |
| Standard deviation | 0.030587528% |
| Minimum | 49.257354736% |
| Maximum | 49.531860352% |
| 1st percentile | 49.326019287% |
| 5th percentile | 49.346008301% |
| 25th percentile | 49.375000000% |
| 75th percentile | 49.416503906% |
| 95th percentile | 49.446563721% |
| 99th percentile | 49.467620850% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
