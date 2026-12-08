# PUF-A: Device 02 vs Device 03

## Comparison

- Device A: device_02
- Device B: device_03
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 318768.903 bits |
| Median | 318767.000 bits |
| Standard deviation | 227.976 bits |
| Minimum | 317,727 bits |
| Maximum | 319,875 bits |
| 1st percentile | 318243.000 bits |
| 5th percentile | 318398.000 bits |
| 25th percentile | 318616.000 bits |
| 75th percentile | 318919.000 bits |
| 95th percentile | 319147.000 bits |
| 99th percentile | 319320.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 48.640274554% |
| Median | 48.639984131% |
| Standard deviation | 0.034786427% |
| Minimum | 48.481292725% |
| Maximum | 48.809051514% |
| 1st percentile | 48.560028076% |
| 5th percentile | 48.583679199% |
| 25th percentile | 48.616943359% |
| 75th percentile | 48.663177490% |
| 95th percentile | 48.697967529% |
| 99th percentile | 48.724365234% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
