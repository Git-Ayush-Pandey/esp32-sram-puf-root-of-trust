# PUF-C: Device 05 vs Device 08

## Comparison

- Device A: device_05
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65582.721 bits |
| Median | 65583.000 bits |
| Standard deviation | 85.044 bits |
| Minimum | 65,161 bits |
| Maximum | 66,002 bits |
| 1st percentile | 65385.000 bits |
| 5th percentile | 65443.000 bits |
| 25th percentile | 65525.000 bits |
| 75th percentile | 65640.000 bits |
| 95th percentile | 65722.000 bits |
| 99th percentile | 65781.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.035645197% |
| Median | 50.035858154% |
| Standard deviation | 0.064883682% |
| Minimum | 49.713897705% |
| Maximum | 50.355529785% |
| 1st percentile | 49.884796143% |
| 5th percentile | 49.929046631% |
| 25th percentile | 49.991607666% |
| 75th percentile | 50.079345703% |
| 95th percentile | 50.141906738% |
| 99th percentile | 50.186920166% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
