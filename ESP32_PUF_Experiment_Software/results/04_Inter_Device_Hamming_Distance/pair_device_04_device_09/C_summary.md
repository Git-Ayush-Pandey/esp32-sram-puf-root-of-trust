# PUF-C: Device 04 vs Device 09

## Comparison

- Device A: device_04
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65006.205 bits |
| Median | 65006.000 bits |
| Standard deviation | 86.171 bits |
| Minimum | 64,582 bits |
| Maximum | 65,391 bits |
| 1st percentile | 64808.000 bits |
| 5th percentile | 64865.000 bits |
| 25th percentile | 64947.000 bits |
| 75th percentile | 65065.000 bits |
| 95th percentile | 65149.000 bits |
| 99th percentile | 65206.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.595798682% |
| Median | 49.595642090% |
| Standard deviation | 0.065743379% |
| Minimum | 49.272155762% |
| Maximum | 49.889373779% |
| 1st percentile | 49.444580078% |
| 5th percentile | 49.488067627% |
| 25th percentile | 49.550628662% |
| 75th percentile | 49.640655518% |
| 95th percentile | 49.704742432% |
| 99th percentile | 49.748229980% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
