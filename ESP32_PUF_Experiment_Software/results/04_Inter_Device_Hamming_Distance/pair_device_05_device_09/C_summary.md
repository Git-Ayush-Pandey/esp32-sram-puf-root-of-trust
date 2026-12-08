# PUF-C: Device 05 vs Device 09

## Comparison

- Device A: device_05
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 64985.874 bits |
| Median | 64986.000 bits |
| Standard deviation | 87.073 bits |
| Minimum | 64,578 bits |
| Maximum | 65,391 bits |
| 1st percentile | 64782.000 bits |
| 5th percentile | 64842.000 bits |
| 25th percentile | 64927.000 bits |
| 75th percentile | 65045.000 bits |
| 95th percentile | 65129.000 bits |
| 99th percentile | 65187.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.580287512% |
| Median | 49.580383301% |
| Standard deviation | 0.066431431% |
| Minimum | 49.269104004% |
| Maximum | 49.889373779% |
| 1st percentile | 49.424743652% |
| 5th percentile | 49.470520020% |
| 25th percentile | 49.535369873% |
| 75th percentile | 49.625396729% |
| 95th percentile | 49.689483643% |
| 99th percentile | 49.733734131% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
