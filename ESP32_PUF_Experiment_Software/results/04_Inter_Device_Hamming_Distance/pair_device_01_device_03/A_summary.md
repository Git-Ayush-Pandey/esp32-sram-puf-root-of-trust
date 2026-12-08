# PUF-A: Device 01 vs Device 03

## Comparison

- Device A: device_01
- Device B: device_03
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 324365.926 bits |
| Median | 324365.000 bits |
| Standard deviation | 191.601 bits |
| Minimum | 323,563 bits |
| Maximum | 325,340 bits |
| 1st percentile | 323925.000 bits |
| 5th percentile | 324052.000 bits |
| 25th percentile | 324237.000 bits |
| 75th percentile | 324494.000 bits |
| 95th percentile | 324682.000 bits |
| 99th percentile | 324823.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.494312406% |
| Median | 49.494171143% |
| Standard deviation | 0.029235958% |
| Minimum | 49.371795654% |
| Maximum | 49.642944336% |
| 1st percentile | 49.427032471% |
| 5th percentile | 49.446411133% |
| 25th percentile | 49.474639893% |
| 75th percentile | 49.513854980% |
| 95th percentile | 49.542541504% |
| 99th percentile | 49.564056396% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
