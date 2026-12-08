# PUF-C: Device 03 vs Device 06

## Comparison

- Device A: device_03
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64576.790 bits |
| Median | 64576.000 bits |
| Standard deviation | 84.670 bits |
| Minimum | 64,183 bits |
| Maximum | 64,975 bits |
| 1st percentile | 64386.000 bits |
| 5th percentile | 64439.000 bits |
| 25th percentile | 64519.000 bits |
| 75th percentile | 64634.000 bits |
| 95th percentile | 64718.000 bits |
| 99th percentile | 64777.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.268180948% |
| Median | 49.267578125% |
| Standard deviation | 0.064597914% |
| Minimum | 48.967742920% |
| Maximum | 49.571990967% |
| 1st percentile | 49.122619629% |
| 5th percentile | 49.163055420% |
| 25th percentile | 49.224090576% |
| 75th percentile | 49.311828613% |
| 95th percentile | 49.375915527% |
| 99th percentile | 49.420928955% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
