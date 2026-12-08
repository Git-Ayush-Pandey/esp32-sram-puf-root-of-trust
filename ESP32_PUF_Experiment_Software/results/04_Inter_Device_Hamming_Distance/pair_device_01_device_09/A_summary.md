# PUF-A: Device 01 vs Device 09

## Comparison

- Device A: device_01
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325566.262 bits |
| Median | 325565.000 bits |
| Standard deviation | 195.511 bits |
| Minimum | 324,651 bits |
| Maximum | 326,447 bits |
| 1st percentile | 325113.000 bits |
| 5th percentile | 325247.000 bits |
| 25th percentile | 325434.000 bits |
| 75th percentile | 325698.000 bits |
| 95th percentile | 325890.000 bits |
| 99th percentile | 326024.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.677469251% |
| Median | 49.677276611% |
| Standard deviation | 0.029832563% |
| Minimum | 49.537811279% |
| Maximum | 49.811859131% |
| 1st percentile | 49.608306885% |
| 5th percentile | 49.628753662% |
| 25th percentile | 49.657287598% |
| 75th percentile | 49.697570801% |
| 95th percentile | 49.726867676% |
| 99th percentile | 49.747314453% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
