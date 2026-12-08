# PUF-A: Device 04 vs Device 05

## Comparison

- Device A: device_04
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 324327.528 bits |
| Median | 324326.000 bits |
| Standard deviation | 192.188 bits |
| Minimum | 323,570 bits |
| Maximum | 325,677 bits |
| 1st percentile | 323893.000 bits |
| 5th percentile | 324015.000 bits |
| 25th percentile | 324197.000 bits |
| 75th percentile | 324456.000 bits |
| 95th percentile | 324643.000 bits |
| 99th percentile | 324774.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.488453337% |
| Median | 49.488220215% |
| Standard deviation | 0.029325623% |
| Minimum | 49.372863770% |
| Maximum | 49.694366455% |
| 1st percentile | 49.422149658% |
| 5th percentile | 49.440765381% |
| 25th percentile | 49.468536377% |
| 75th percentile | 49.508056641% |
| 95th percentile | 49.536590576% |
| 99th percentile | 49.556579590% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
