# PUF-C: Device 02 vs Device 09

## Comparison

- Device A: device_02
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64425.667 bits |
| Median | 64427.000 bits |
| Standard deviation | 86.940 bits |
| Minimum | 63,973 bits |
| Maximum | 64,827 bits |
| 1st percentile | 64217.000 bits |
| 5th percentile | 64281.000 bits |
| 25th percentile | 64368.000 bits |
| 75th percentile | 64484.000 bits |
| 95th percentile | 64566.000 bits |
| 99th percentile | 64624.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.152883418% |
| Median | 49.153900146% |
| Standard deviation | 0.066329972% |
| Minimum | 48.807525635% |
| Maximum | 49.459075928% |
| 1st percentile | 48.993682861% |
| 5th percentile | 49.042510986% |
| 25th percentile | 49.108886719% |
| 75th percentile | 49.197387695% |
| 95th percentile | 49.259948730% |
| 99th percentile | 49.304199219% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
