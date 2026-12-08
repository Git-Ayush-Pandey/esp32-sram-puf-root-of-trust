# PUF-C: Device 04 vs Device 07

## Comparison

- Device A: device_04
- Device B: device_07
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64923.591 bits |
| Median | 64923.000 bits |
| Standard deviation | 86.419 bits |
| Minimum | 64,548 bits |
| Maximum | 65,352 bits |
| 1st percentile | 64727.000 bits |
| 5th percentile | 64783.000 bits |
| 25th percentile | 64865.000 bits |
| 75th percentile | 64981.000 bits |
| 95th percentile | 65067.000 bits |
| 99th percentile | 65129.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.532769154% |
| Median | 49.532318115% |
| Standard deviation | 0.065932290% |
| Minimum | 49.246215820% |
| Maximum | 49.859619141% |
| 1st percentile | 49.382781982% |
| 5th percentile | 49.425506592% |
| 25th percentile | 49.488067627% |
| 75th percentile | 49.576568604% |
| 95th percentile | 49.642181396% |
| 99th percentile | 49.689483643% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
