# PUF-C: Device 01 vs Device 06

## Comparison

- Device A: device_01
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65414.759 bits |
| Median | 65415.000 bits |
| Standard deviation | 82.825 bits |
| Minimum | 65,031 bits |
| Maximum | 65,824 bits |
| 1st percentile | 65223.000 bits |
| 5th percentile | 65278.000 bits |
| 25th percentile | 65359.000 bits |
| 75th percentile | 65471.000 bits |
| 95th percentile | 65550.000 bits |
| 99th percentile | 65606.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.907500406% |
| Median | 49.907684326% |
| Standard deviation | 0.063190691% |
| Minimum | 49.614715576% |
| Maximum | 50.219726562% |
| 1st percentile | 49.761199951% |
| 5th percentile | 49.803161621% |
| 25th percentile | 49.864959717% |
| 75th percentile | 49.950408936% |
| 95th percentile | 50.010681152% |
| 99th percentile | 50.053405762% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
