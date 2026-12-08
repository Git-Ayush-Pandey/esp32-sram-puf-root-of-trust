# PUF-A: Device 08 vs Device 09

## Comparison

- Device A: device_08
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328341.460 bits |
| Median | 328341.000 bits |
| Standard deviation | 193.777 bits |
| Minimum | 327,447 bits |
| Maximum | 329,176 bits |
| 1st percentile | 327893.000 bits |
| 5th percentile | 328023.000 bits |
| 25th percentile | 328210.000 bits |
| 75th percentile | 328472.000 bits |
| 95th percentile | 328662.000 bits |
| 99th percentile | 328793.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.100930788% |
| Median | 50.100860596% |
| Standard deviation | 0.029567963% |
| Minimum | 49.964447021% |
| Maximum | 50.228271484% |
| 1st percentile | 50.032501221% |
| 5th percentile | 50.052337646% |
| 25th percentile | 50.080871582% |
| 75th percentile | 50.120849609% |
| 95th percentile | 50.149841309% |
| 99th percentile | 50.169830322% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
