# PUF-C: Device 06 vs Device 08

## Comparison

- Device A: device_06
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65472.668 bits |
| Median | 65472.000 bits |
| Standard deviation | 84.619 bits |
| Minimum | 65,007 bits |
| Maximum | 65,831 bits |
| 1st percentile | 65279.000 bits |
| 5th percentile | 65335.000 bits |
| 25th percentile | 65415.000 bits |
| 75th percentile | 65530.000 bits |
| 95th percentile | 65614.000 bits |
| 99th percentile | 65671.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.951681586% |
| Median | 49.951171875% |
| Standard deviation | 0.064558981% |
| Minimum | 49.596405029% |
| Maximum | 50.225067139% |
| 1st percentile | 49.803924561% |
| 5th percentile | 49.846649170% |
| 25th percentile | 49.907684326% |
| 75th percentile | 49.995422363% |
| 95th percentile | 50.059509277% |
| 99th percentile | 50.102996826% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
