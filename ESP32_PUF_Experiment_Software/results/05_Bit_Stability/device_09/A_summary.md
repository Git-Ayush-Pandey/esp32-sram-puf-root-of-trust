# Analysis 05 — PUF-A Bit Stability

- Device: device_09
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958437477 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102513253 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.500318523 |
| Median P(1) | 0.502000000 |
| Mean flip rate | 0.041562523 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 499,767 | 76.258392% |
| 99.50% | 484,982 | 74.002380% |
| 99.90% | 458,572 | 69.972534% |
| 99.99% | 440,722 | 67.248840% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.