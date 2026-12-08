# PUF-C: Device 02 vs Device 05

## Comparison

- Device A: device_02
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64608.375 bits |
| Median | 64608.000 bits |
| Standard deviation | 84.937 bits |
| Minimum | 64,218 bits |
| Maximum | 65,037 bits |
| 1st percentile | 64412.000 bits |
| 5th percentile | 64469.000 bits |
| 25th percentile | 64551.000 bits |
| 75th percentile | 64666.000 bits |
| 95th percentile | 64748.000 bits |
| 99th percentile | 64805.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.292278638% |
| Median | 49.291992188% |
| Standard deviation | 0.064801428% |
| Minimum | 48.994445801% |
| Maximum | 49.619293213% |
| 1st percentile | 49.142456055% |
| 5th percentile | 49.185943604% |
| 25th percentile | 49.248504639% |
| 75th percentile | 49.336242676% |
| 95th percentile | 49.398803711% |
| 99th percentile | 49.442291260% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
