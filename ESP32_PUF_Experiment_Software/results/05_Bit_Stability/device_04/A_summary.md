# Analysis 05 — PUF-A Bit Stability

- Device: device_04
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958401282 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102771223 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.499952844 |
| Median P(1) | 0.500000000 |
| Mean flip rate | 0.041598718 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 500,507 | 76.371307% |
| 99.50% | 485,705 | 74.112701% |
| 99.90% | 459,000 | 70.037842% |
| 99.99% | 436,344 | 66.580811% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.