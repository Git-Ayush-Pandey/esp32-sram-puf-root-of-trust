# PUF-C: Device 04 vs Device 05

## Comparison

- Device A: device_04
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64693.808 bits |
| Median | 64694.000 bits |
| Standard deviation | 84.516 bits |
| Minimum | 64,322 bits |
| Maximum | 65,094 bits |
| 1st percentile | 64499.000 bits |
| 5th percentile | 64555.000 bits |
| 25th percentile | 64637.000 bits |
| 75th percentile | 64751.000 bits |
| 95th percentile | 64833.000 bits |
| 99th percentile | 64891.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.357458656% |
| Median | 49.357604980% |
| Standard deviation | 0.064480418% |
| Minimum | 49.073791504% |
| Maximum | 49.662780762% |
| 1st percentile | 49.208831787% |
| 5th percentile | 49.251556396% |
| 25th percentile | 49.314117432% |
| 75th percentile | 49.401092529% |
| 95th percentile | 49.463653564% |
| 99th percentile | 49.507904053% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
