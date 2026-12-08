# PUF-C: Device 03 vs Device 08

## Comparison

- Device A: device_03
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65693.419 bits |
| Median | 65693.000 bits |
| Standard deviation | 85.453 bits |
| Minimum | 65,282 bits |
| Maximum | 66,054 bits |
| 1st percentile | 65495.000 bits |
| 5th percentile | 65553.000 bits |
| 25th percentile | 65636.000 bits |
| 75th percentile | 65751.000 bits |
| 95th percentile | 65834.000 bits |
| 99th percentile | 65891.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.120101370% |
| Median | 50.119781494% |
| Standard deviation | 0.065195411% |
| Minimum | 49.806213379% |
| Maximum | 50.395202637% |
| 1st percentile | 49.968719482% |
| 5th percentile | 50.012969971% |
| 25th percentile | 50.076293945% |
| 75th percentile | 50.164031982% |
| 95th percentile | 50.227355957% |
| 99th percentile | 50.270843506% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
