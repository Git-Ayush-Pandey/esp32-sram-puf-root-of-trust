# PUF-A: Device 01 vs Device 08

## Comparison

- Device A: device_01
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328827.457 bits |
| Median | 328830.000 bits |
| Standard deviation | 194.108 bits |
| Minimum | 327,948 bits |
| Maximum | 329,712 bits |
| 1st percentile | 328369.000 bits |
| 5th percentile | 328504.000 bits |
| 25th percentile | 328698.000 bits |
| 75th percentile | 328959.000 bits |
| 95th percentile | 329143.000 bits |
| 99th percentile | 329273.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.175088041% |
| Median | 50.175476074% |
| Standard deviation | 0.029618588% |
| Minimum | 50.040893555% |
| Maximum | 50.310058594% |
| 1st percentile | 50.105133057% |
| 5th percentile | 50.125732422% |
| 25th percentile | 50.155334473% |
| 75th percentile | 50.195159912% |
| 95th percentile | 50.223236084% |
| 99th percentile | 50.243072510% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
