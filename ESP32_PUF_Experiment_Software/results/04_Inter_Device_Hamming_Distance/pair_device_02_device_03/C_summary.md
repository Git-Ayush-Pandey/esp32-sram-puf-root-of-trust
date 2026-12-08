# PUF-C: Device 02 vs Device 03

## Comparison

- Device A: device_02
- Device B: device_03
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64535.726 bits |
| Median | 64536.000 bits |
| Standard deviation | 84.900 bits |
| Minimum | 64,116 bits |
| Maximum | 64,945 bits |
| 1st percentile | 64338.000 bits |
| 5th percentile | 64396.000 bits |
| 25th percentile | 64478.000 bits |
| 75th percentile | 64593.000 bits |
| 95th percentile | 64675.000 bits |
| 99th percentile | 64732.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.236851585% |
| Median | 49.237060547% |
| Standard deviation | 0.064773530% |
| Minimum | 48.916625977% |
| Maximum | 49.549102783% |
| 1st percentile | 49.085998535% |
| 5th percentile | 49.130249023% |
| 25th percentile | 49.192810059% |
| 75th percentile | 49.280548096% |
| 95th percentile | 49.343109131% |
| 99th percentile | 49.386596680% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
