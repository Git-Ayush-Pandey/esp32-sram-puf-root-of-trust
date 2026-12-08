# PUF-A: Device 01 vs Device 07

## Comparison

- Device A: device_01
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 325858.901 bits |
| Median | 325859.000 bits |
| Standard deviation | 188.734 bits |
| Minimum | 324,903 bits |
| Maximum | 326,701 bits |
| 1st percentile | 325419.000 bits |
| 5th percentile | 325549.000 bits |
| 25th percentile | 325732.000 bits |
| 75th percentile | 325986.000 bits |
| 95th percentile | 326170.000 bits |
| 99th percentile | 326297.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.722122365% |
| Median | 49.722137451% |
| Standard deviation | 0.028798535% |
| Minimum | 49.576263428% |
| Maximum | 49.850616455% |
| 1st percentile | 49.654998779% |
| 5th percentile | 49.674835205% |
| 25th percentile | 49.702758789% |
| 75th percentile | 49.741516113% |
| 95th percentile | 49.769592285% |
| 99th percentile | 49.788970947% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
