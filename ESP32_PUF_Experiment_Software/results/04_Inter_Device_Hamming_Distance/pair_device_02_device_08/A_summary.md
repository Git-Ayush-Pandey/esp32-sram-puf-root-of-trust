# PUF-A: Device 02 vs Device 08

## Comparison

- Device A: device_02
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328786.006 bits |
| Median | 328786.000 bits |
| Standard deviation | 192.245 bits |
| Minimum | 327,815 bits |
| Maximum | 329,628 bits |
| 1st percentile | 328340.000 bits |
| 5th percentile | 328469.000 bits |
| 25th percentile | 328656.000 bits |
| 75th percentile | 328916.000 bits |
| 95th percentile | 329103.000 bits |
| 99th percentile | 329232.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.168763156% |
| Median | 50.168762207% |
| Standard deviation | 0.029334224% |
| Minimum | 50.020599365% |
| Maximum | 50.297241211% |
| 1st percentile | 50.100708008% |
| 5th percentile | 50.120391846% |
| 25th percentile | 50.148925781% |
| 75th percentile | 50.188598633% |
| 95th percentile | 50.217132568% |
| 99th percentile | 50.236816406% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
