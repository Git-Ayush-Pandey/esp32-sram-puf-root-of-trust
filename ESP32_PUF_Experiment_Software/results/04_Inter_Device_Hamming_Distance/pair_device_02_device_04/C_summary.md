# PUF-C: Device 02 vs Device 04

## Comparison

- Device A: device_02
- Device B: device_04
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64553.731 bits |
| Median | 64553.000 bits |
| Standard deviation | 87.482 bits |
| Minimum | 64,182 bits |
| Maximum | 65,014 bits |
| 1st percentile | 64353.000 bits |
| 5th percentile | 64411.000 bits |
| 25th percentile | 64495.000 bits |
| 75th percentile | 64611.000 bits |
| 95th percentile | 64699.000 bits |
| 99th percentile | 64764.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.250587903% |
| Median | 49.250030518% |
| Standard deviation | 0.066743572% |
| Minimum | 48.966979980% |
| Maximum | 49.601745605% |
| 1st percentile | 49.097442627% |
| 5th percentile | 49.141693115% |
| 25th percentile | 49.205780029% |
| 75th percentile | 49.294281006% |
| 95th percentile | 49.361419678% |
| 99th percentile | 49.411010742% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
