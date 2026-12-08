# PUF-C: Device 01 vs Device 08

## Comparison

- Device A: device_01
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65708.545 bits |
| Median | 65709.000 bits |
| Standard deviation | 85.731 bits |
| Minimum | 65,312 bits |
| Maximum | 66,168 bits |
| 1st percentile | 65509.000 bits |
| 5th percentile | 65568.000 bits |
| 25th percentile | 65651.000 bits |
| 75th percentile | 65766.000 bits |
| 95th percentile | 65849.000 bits |
| 99th percentile | 65911.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.131641133% |
| Median | 50.131988525% |
| Standard deviation | 0.065407232% |
| Minimum | 49.829101562% |
| Maximum | 50.482177734% |
| 1st percentile | 49.979400635% |
| 5th percentile | 50.024414062% |
| 25th percentile | 50.087738037% |
| 75th percentile | 50.175476074% |
| 95th percentile | 50.238800049% |
| 99th percentile | 50.286102295% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
