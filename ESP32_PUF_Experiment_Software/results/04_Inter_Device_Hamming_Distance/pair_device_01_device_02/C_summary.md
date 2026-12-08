# PUF-C: Device 01 vs Device 02

## Comparison

- Device A: device_01
- Device B: device_02
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65244.791 bits |
| Median | 65244.000 bits |
| Standard deviation | 85.931 bits |
| Minimum | 64,853 bits |
| Maximum | 65,656 bits |
| 1st percentile | 65048.000 bits |
| 5th percentile | 65105.000 bits |
| 25th percentile | 65186.000 bits |
| 75th percentile | 65303.000 bits |
| 95th percentile | 65387.000 bits |
| 99th percentile | 65447.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.777824945% |
| Median | 49.777221680% |
| Standard deviation | 0.065560365% |
| Minimum | 49.478912354% |
| Maximum | 50.091552734% |
| 1st percentile | 49.627685547% |
| 5th percentile | 49.671173096% |
| 25th percentile | 49.732971191% |
| 75th percentile | 49.822235107% |
| 95th percentile | 49.886322021% |
| 99th percentile | 49.932098389% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
