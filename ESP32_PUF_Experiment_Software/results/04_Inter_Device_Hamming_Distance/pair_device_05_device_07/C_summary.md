# PUF-C: Device 05 vs Device 07

## Comparison

- Device A: device_05
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64681.850 bits |
| Median | 64682.000 bits |
| Standard deviation | 88.860 bits |
| Minimum | 64,260 bits |
| Maximum | 65,095 bits |
| 1st percentile | 64478.000 bits |
| 5th percentile | 64535.000 bits |
| 25th percentile | 64621.000 bits |
| 75th percentile | 64742.000 bits |
| 95th percentile | 64828.000 bits |
| 99th percentile | 64886.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.348335184% |
| Median | 49.348449707% |
| Standard deviation | 0.067795021% |
| Minimum | 49.026489258% |
| Maximum | 49.663543701% |
| 1st percentile | 49.192810059% |
| 5th percentile | 49.236297607% |
| 25th percentile | 49.301910400% |
| 75th percentile | 49.394226074% |
| 95th percentile | 49.459838867% |
| 99th percentile | 49.504089355% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
