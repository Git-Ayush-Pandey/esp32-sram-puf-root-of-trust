# PUF-C: Device 03 vs Device 09

## Comparison

- Device A: device_03
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64628.445 bits |
| Median | 64629.000 bits |
| Standard deviation | 86.998 bits |
| Minimum | 64,204 bits |
| Maximum | 65,052 bits |
| 1st percentile | 64425.000 bits |
| 5th percentile | 64486.000 bits |
| 25th percentile | 64570.000 bits |
| 75th percentile | 64687.000 bits |
| 95th percentile | 64771.000 bits |
| 99th percentile | 64832.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.307590331% |
| Median | 49.308013916% |
| Standard deviation | 0.066374535% |
| Minimum | 48.983764648% |
| Maximum | 49.630737305% |
| 1st percentile | 49.152374268% |
| 5th percentile | 49.198913574% |
| 25th percentile | 49.263000488% |
| 75th percentile | 49.352264404% |
| 95th percentile | 49.416351318% |
| 99th percentile | 49.462890625% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
