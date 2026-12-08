# PUF-A: Device 06 vs Device 08

## Comparison

- Device A: device_06
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328812.830 bits |
| Median | 328811.000 bits |
| Standard deviation | 193.737 bits |
| Minimum | 327,965 bits |
| Maximum | 329,687 bits |
| 1st percentile | 328367.000 bits |
| 5th percentile | 328496.000 bits |
| 25th percentile | 328682.000 bits |
| 75th percentile | 328943.000 bits |
| 95th percentile | 329135.000 bits |
| 99th percentile | 329268.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.172856212% |
| Median | 50.172576904% |
| Standard deviation | 0.029561852% |
| Minimum | 50.043487549% |
| Maximum | 50.306243896% |
| 1st percentile | 50.104827881% |
| 5th percentile | 50.124511719% |
| 25th percentile | 50.152893066% |
| 75th percentile | 50.192718506% |
| 95th percentile | 50.222015381% |
| 99th percentile | 50.242309570% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
