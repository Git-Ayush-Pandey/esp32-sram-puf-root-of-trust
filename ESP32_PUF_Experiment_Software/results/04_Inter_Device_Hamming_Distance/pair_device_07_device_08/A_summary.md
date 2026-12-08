# PUF-A: Device 07 vs Device 08

## Comparison

- Device A: device_07
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 329104.436 bits |
| Median | 329102.000 bits |
| Standard deviation | 190.626 bits |
| Minimum | 328,224 bits |
| Maximum | 330,083 bits |
| 1st percentile | 328669.000 bits |
| 5th percentile | 328796.000 bits |
| 25th percentile | 328975.000 bits |
| 75th percentile | 329232.000 bits |
| 95th percentile | 329422.000 bits |
| 99th percentile | 329558.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.217351725% |
| Median | 50.216979980% |
| Standard deviation | 0.029087240% |
| Minimum | 50.083007812% |
| Maximum | 50.366668701% |
| 1st percentile | 50.150909424% |
| 5th percentile | 50.170288086% |
| 25th percentile | 50.197601318% |
| 75th percentile | 50.236816406% |
| 95th percentile | 50.265808105% |
| 99th percentile | 50.286560059% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
