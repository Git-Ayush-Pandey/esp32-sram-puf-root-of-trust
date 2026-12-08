# Analysis 05 — PUF-A Bit Stability

- Device: device_05
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958754318 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102147204 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.499878284 |
| Median P(1) | 0.499000000 |
| Mean flip rate | 0.041245682 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 500,549 | 76.377716% |
| 99.50% | 485,808 | 74.128418% |
| 99.90% | 459,638 | 70.135193% |
| 99.99% | 441,967 | 67.438812% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.