# PUF-C: Device 05 vs Device 06

## Comparison

- Device A: device_05
- Device B: device_06
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64839.836 bits |
| Median | 64840.000 bits |
| Standard deviation | 86.526 bits |
| Minimum | 64,410 bits |
| Maximum | 65,285 bits |
| 1st percentile | 64636.990 bits |
| 5th percentile | 64698.000 bits |
| 25th percentile | 64782.000 bits |
| 75th percentile | 64898.000 bits |
| 95th percentile | 64982.000 bits |
| 99th percentile | 65042.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.468869118% |
| Median | 49.468994141% |
| Standard deviation | 0.066013895% |
| Minimum | 49.140930176% |
| Maximum | 49.808502197% |
| 1st percentile | 49.314109802% |
| 5th percentile | 49.360656738% |
| 25th percentile | 49.424743652% |
| 75th percentile | 49.513244629% |
| 95th percentile | 49.577331543% |
| 99th percentile | 49.623107910% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
