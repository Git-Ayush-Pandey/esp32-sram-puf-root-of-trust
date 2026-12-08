# PUF-A: Device 03 vs Device 08

## Comparison

- Device A: device_03
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328807.540 bits |
| Median | 328807.000 bits |
| Standard deviation | 187.402 bits |
| Minimum | 327,952 bits |
| Maximum | 329,988 bits |
| 1st percentile | 328374.000 bits |
| 5th percentile | 328501.000 bits |
| 25th percentile | 328681.000 bits |
| 75th percentile | 328933.000 bits |
| 95th percentile | 329115.000 bits |
| 99th percentile | 329247.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.172048968% |
| Median | 50.171966553% |
| Standard deviation | 0.028595276% |
| Minimum | 50.041503906% |
| Maximum | 50.352172852% |
| 1st percentile | 50.105895996% |
| 5th percentile | 50.125274658% |
| 25th percentile | 50.152740479% |
| 75th percentile | 50.191192627% |
| 95th percentile | 50.218963623% |
| 99th percentile | 50.239105225% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
