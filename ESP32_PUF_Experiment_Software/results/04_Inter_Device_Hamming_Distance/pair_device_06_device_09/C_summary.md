# PUF-C: Device 06 vs Device 09

## Comparison

- Device A: device_06
- Device B: device_09
- Readings per device: 1,000
- Total comparisons: 1,000,000
- Region size: 16,384 bytes
- Region size: 131,072 bits

## Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 65268.879 bits |
| Median | 65268.000 bits |
| Standard deviation | 84.746 bits |
| Minimum | 64,880 bits |
| Maximum | 65,686 bits |
| 1st percentile | 65074.000 bits |
| 5th percentile | 65130.000 bits |
| 25th percentile | 65212.000 bits |
| 75th percentile | 65326.000 bits |
| 95th percentile | 65409.000 bits |
| 99th percentile | 65469.000 bits |

## Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 49.796202939% |
| Median | 49.795532227% |
| Standard deviation | 0.064655874% |
| Minimum | 49.499511719% |
| Maximum | 50.114440918% |
| 1st percentile | 49.647521973% |
| 5th percentile | 49.690246582% |
| 25th percentile | 49.752807617% |
| 75th percentile | 49.839782715% |
| 95th percentile | 49.903106689% |
| 99th percentile | 49.948883057% |

## Interpretation

Inter-device Hamming distance measures how different
responses from two different physical devices are.

For an ideal unbiased PUF, the normalized inter-device
Hamming distance should be close to 50%.

Higher separation between inter-device and intra-device
Hamming distance improves authentication reliability.
