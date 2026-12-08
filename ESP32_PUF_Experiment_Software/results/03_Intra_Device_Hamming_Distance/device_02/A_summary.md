# Device 02 — PUF-A
## Exhaustive Intra-Device Hamming Distance

### Dataset

- Readings: 1,000
- Unique reading pairs: 499,500
- Region size: 81,920 bytes
- Region size: 655,360 bits

### Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 38023.652 bits |
| Median | 37904.000 bits |
| Standard deviation | 682.942 bits |
| Minimum | 35,910 bits |
| Maximum | 42,223 bits |
| 1st percentile | 36787.000 bits |
| 5th percentile | 37082.000 bits |
| 25th percentile | 37529.000 bits |
| 75th percentile | 38471.000 bits |
| 95th percentile | 39247.000 bits |
| 99th percentile | 39874.000 bits |

### Normalized Hamming Distance

| Metric | Value |
|---|---:|
| Mean | 5.801948897% |
| Median | 5.783691406% |
| Standard deviation | 0.104208715% |
| Minimum | 5.479431152% |
| Maximum | 6.442718506% |
| 1st percentile | 5.613250732% |
| 5th percentile | 5.658264160% |
| 25th percentile | 5.726470947% |
| 75th percentile | 5.870208740% |
| 95th percentile | 5.988616943% |
| 99th percentile | 6.084289551% |

### Interpretation

This analysis compares every unique pair of repeated responses
from the same physical ESP32.

A lower intra-device Hamming distance indicates greater
repeatability and reliability of the SRAM-PUF response.

This analysis measures **reliability**, not uniqueness.
Inter-device Hamming distance will be evaluated separately.
