# PUF-C: Device 03 vs Device 07

## Comparison

- Device A: device_03
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64266.353 bits |
| Median | 64267.000 bits |
| Standard deviation | 87.651 bits |
| Minimum | 63,823 bits |
| Maximum | 64,692 bits |
| 1st percentile | 64061.000 bits |
| 5th percentile | 64122.000 bits |
| 25th percentile | 64207.000 bits |
| 75th percentile | 64326.000 bits |
| 95th percentile | 64409.000 bits |
| 99th percentile | 64467.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.031336455% |
| Median | 49.031829834% |
| Standard deviation | 0.066872079% |
| Minimum | 48.693084717% |
| Maximum | 49.356079102% |
| 1st percentile | 48.874664307% |
| 5th percentile | 48.921203613% |
| 25th percentile | 48.986053467% |
| 75th percentile | 49.076843262% |
| 95th percentile | 49.140167236% |
| 99th percentile | 49.184417725% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
