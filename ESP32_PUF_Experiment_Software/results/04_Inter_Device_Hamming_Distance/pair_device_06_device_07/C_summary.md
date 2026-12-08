# PUF-C: Device 06 vs Device 07

## Comparison

- Device A: device_06
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64844.169 bits |
| Median | 64844.000 bits |
| Standard deviation | 86.916 bits |
| Minimum | 64,398 bits |
| Maximum | 65,238 bits |
| 1st percentile | 64640.000 bits |
| 5th percentile | 64701.000 bits |
| 25th percentile | 64786.000 bits |
| 75th percentile | 64903.000 bits |
| 95th percentile | 64987.000 bits |
| 99th percentile | 65045.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.472174638% |
| Median | 49.472045898% |
| Standard deviation | 0.066311455% |
| Minimum | 49.131774902% |
| Maximum | 49.772644043% |
| 1st percentile | 49.316406250% |
| 5th percentile | 49.362945557% |
| 25th percentile | 49.427795410% |
| 75th percentile | 49.517059326% |
| 95th percentile | 49.581146240% |
| 99th percentile | 49.625396729% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
