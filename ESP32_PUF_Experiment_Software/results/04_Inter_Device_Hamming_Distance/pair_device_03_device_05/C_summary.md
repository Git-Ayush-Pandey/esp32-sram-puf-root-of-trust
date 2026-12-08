# PUF-C: Device 03 vs Device 05

## Comparison

- Device A: device_03
- Device B: device_05
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64227.500 bits |
| Median | 64228.000 bits |
| Standard deviation | 86.277 bits |
| Minimum | 63,813 bits |
| Maximum | 64,608 bits |
| 1st percentile | 64024.000 bits |
| 5th percentile | 64084.000 bits |
| 25th percentile | 64170.000 bits |
| 75th percentile | 64286.000 bits |
| 95th percentile | 64369.000 bits |
| 99th percentile | 64426.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.001693434% |
| Median | 49.002075195% |
| Standard deviation | 0.065823905% |
| Minimum | 48.685455322% |
| Maximum | 49.291992188% |
| 1st percentile | 48.846435547% |
| 5th percentile | 48.892211914% |
| 25th percentile | 48.957824707% |
| 75th percentile | 49.046325684% |
| 95th percentile | 49.109649658% |
| 99th percentile | 49.153137207% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
