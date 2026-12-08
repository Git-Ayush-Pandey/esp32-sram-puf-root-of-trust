# PUF-A: Device 05 vs Device 07

## Comparison

- Device A: device_05
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 81,920 bytes
- Region size: 655,360 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 323423.110 bits |
| Median | 323423.000 bits |
| Standard deviation | 188.701 bits |
| Minimum | 322,509 bits |
| Maximum | 324,225 bits |
| 1st percentile | 322983.000 bits |
| 5th percentile | 323113.000 bits |
| 25th percentile | 323296.000 bits |
| 75th percentile | 323551.000 bits |
| 95th percentile | 323734.000 bits |
| 99th percentile | 323859.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.350450201% |
| Median | 49.350433350% |
| Standard deviation | 0.028793480% |
| Minimum | 49.210968018% |
| Maximum | 49.472808838% |
| 1st percentile | 49.283294678% |
| 5th percentile | 49.303131104% |
| 25th percentile | 49.331054688% |
| 75th percentile | 49.369964600% |
| 95th percentile | 49.397888184% |
| 99th percentile | 49.416961670% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
