# PUF-A: Device 04 vs Device 08

## Comparison

- Device A: device_04
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 328435.154 bits |
| Median | 328436.000 bits |
| Standard deviation | 189.771 bits |
| Minimum | 327,507 bits |
| Maximum | 329,395 bits |
| 1st percentile | 327990.000 bits |
| 5th percentile | 328121.000 bits |
| 25th percentile | 328308.000 bits |
| 75th percentile | 328563.000 bits |
| 95th percentile | 328746.000 bits |
| 99th percentile | 328876.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.115227322% |
| Median | 50.115356445% |
| Standard deviation | 0.028956788% |
| Minimum | 49.973602295% |
| Maximum | 50.261688232% |
| 1st percentile | 50.047302246% |
| 5th percentile | 50.067291260% |
| 25th percentile | 50.095825195% |
| 75th percentile | 50.134735107% |
| 95th percentile | 50.162658691% |
| 99th percentile | 50.182495117% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
