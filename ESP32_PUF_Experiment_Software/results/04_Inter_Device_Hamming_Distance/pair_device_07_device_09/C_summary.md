# PUF-C: Device 07 vs Device 09

## Comparison

- Device A: device_07
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65001.653 bits |
| Median | 65002.000 bits |
| Standard deviation | 84.230 bits |
| Minimum | 64,562 bits |
| Maximum | 65,421 bits |
| 1st percentile | 64802.000 bits |
| 5th percentile | 64862.000 bits |
| 25th percentile | 64946.000 bits |
| 75th percentile | 65058.000 bits |
| 95th percentile | 65139.000 bits |
| 99th percentile | 65196.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.592325346% |
| Median | 49.592590332% |
| Standard deviation | 0.064262619% |
| Minimum | 49.256896973% |
| Maximum | 49.912261963% |
| 1st percentile | 49.440002441% |
| 5th percentile | 49.485778809% |
| 25th percentile | 49.549865723% |
| 75th percentile | 49.635314941% |
| 95th percentile | 49.697113037% |
| 99th percentile | 49.740600586% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
