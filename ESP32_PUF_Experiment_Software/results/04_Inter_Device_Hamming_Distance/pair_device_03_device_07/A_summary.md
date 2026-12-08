# PUF-A: Device 03 vs Device 07

## Comparison

- Device A: device_03
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 321617.623 bits |
| Median | 321620.000 bits |
| Standard deviation | 208.318 bits |
| Minimum | 320,662 bits |
| Maximum | 322,699 bits |
| 1st percentile | 321122.000 bits |
| 5th percentile | 321272.000 bits |
| 25th percentile | 321479.000 bits |
| 75th percentile | 321758.000 bits |
| 95th percentile | 321956.000 bits |
| 99th percentile | 322103.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.074954715% |
| Median | 49.075317383% |
| Standard deviation | 0.031786864% |
| Minimum | 48.929138184% |
| Maximum | 49.239959717% |
| 1st percentile | 48.999328613% |
| 5th percentile | 49.022216797% |
| 25th percentile | 49.053802490% |
| 75th percentile | 49.096374512% |
| 95th percentile | 49.126586914% |
| 99th percentile | 49.149017334% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
