# PUF-C: Device 02 vs Device 08

## Comparison

- Device A: device_02
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65499.505 bits |
| Median | 65499.000 bits |
| Standard deviation | 83.977 bits |
| Minimum | 65,093 bits |
| Maximum | 65,858 bits |
| 1st percentile | 65306.000 bits |
| 5th percentile | 65362.000 bits |
| 25th percentile | 65442.000 bits |
| 75th percentile | 65557.000 bits |
| 95th percentile | 65638.000 bits |
| 99th percentile | 65693.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.972156235% |
| Median | 49.971771240% |
| Standard deviation | 0.064069546% |
| Minimum | 49.662017822% |
| Maximum | 50.245666504% |
| 1st percentile | 49.824523926% |
| 5th percentile | 49.867248535% |
| 25th percentile | 49.928283691% |
| 75th percentile | 50.016021729% |
| 95th percentile | 50.077819824% |
| 99th percentile | 50.119781494% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
