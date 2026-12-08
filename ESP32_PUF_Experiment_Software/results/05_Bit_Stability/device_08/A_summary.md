# Analysis 05 — PUF-A Bit Stability

- Device: device_08
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958277737 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102743478 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.500909122 |
| Median P(1) | 0.507000000 |
| Mean flip rate | 0.041722263 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 499,007 | 76.142426% |
| 99.50% | 483,547 | 73.783417% |
| 99.90% | 456,944 | 69.724121% |
| 99.99% | 439,043 | 66.992645% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.