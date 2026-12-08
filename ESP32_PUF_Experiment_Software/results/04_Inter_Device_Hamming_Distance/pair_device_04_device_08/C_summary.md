# PUF-C: Device 04 vs Device 08

## Comparison

- Device A: device_04
- Device B: device_08
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65607.378 bits |
| Median | 65607.000 bits |
| Standard deviation | 87.330 bits |
| Minimum | 65,196 bits |
| Maximum | 66,006 bits |
| 1st percentile | 65402.000 bits |
| 5th percentile | 65464.000 bits |
| 25th percentile | 65549.000 bits |
| 75th percentile | 65666.000 bits |
| 95th percentile | 65751.000 bits |
| 99th percentile | 65811.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 50.054457460% |
| Median | 50.054168701% |
| Standard deviation | 0.066627540% |
| Minimum | 49.740600586% |
| Maximum | 50.358581543% |
| 1st percentile | 49.897766113% |
| 5th percentile | 49.945068359% |
| 25th percentile | 50.009918213% |
| 75th percentile | 50.099182129% |
| 95th percentile | 50.164031982% |
| 99th percentile | 50.209808350% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
