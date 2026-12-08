# PUF-A: Device 05 vs Device 06

## Comparison

- Device A: device_05
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325969.531 bits |
| Median | 325970.000 bits |
| Standard deviation | 193.484 bits |
| Minimum | 325,011 bits |
| Maximum | 326,825 bits |
| 1st percentile | 325515.000 bits |
| 5th percentile | 325651.000 bits |
| 25th percentile | 325839.000 bits |
| 75th percentile | 326100.000 bits |
| 95th percentile | 326288.000 bits |
| 99th percentile | 326414.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.739003074% |
| Median | 49.739074707% |
| Standard deviation | 0.029523349% |
| Minimum | 49.592742920% |
| Maximum | 49.869537354% |
| 1st percentile | 49.669647217% |
| 5th percentile | 49.690399170% |
| 25th percentile | 49.719085693% |
| 75th percentile | 49.758911133% |
| 95th percentile | 49.787597656% |
| 99th percentile | 49.806823730% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
