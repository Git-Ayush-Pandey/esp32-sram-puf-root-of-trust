# PUF-A: Device 05 vs Device 08

## Comparison

- Device A: device_05
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328698.728 bits |
| Median | 328697.000 bits |
| Standard deviation | 195.777 bits |
| Minimum | 327,687 bits |
| Maximum | 329,619 bits |
| 1st percentile | 328248.000 bits |
| 5th percentile | 328380.000 bits |
| 25th percentile | 328566.000 bits |
| 75th percentile | 328829.000 bits |
| 95th percentile | 329023.000 bits |
| 99th percentile | 329161.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.155445522% |
| Median | 50.155181885% |
| Standard deviation | 0.029873206% |
| Minimum | 50.001068115% |
| Maximum | 50.295867920% |
| 1st percentile | 50.086669922% |
| 5th percentile | 50.106811523% |
| 25th percentile | 50.135192871% |
| 75th percentile | 50.175323486% |
| 95th percentile | 50.204925537% |
| 99th percentile | 50.225982666% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
