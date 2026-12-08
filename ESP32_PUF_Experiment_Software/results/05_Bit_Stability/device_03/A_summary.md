# Analysis 05 — PUF-A Bit Stability

- Device: device_03
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.959529797 |
| Median stability | 1.000000000 |
| Standard deviation | 0.101313455 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.501262189 |
| Median P(1) | 0.510000000 |
| Mean flip rate | 0.040470203 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 503,601 | 76.843414% |
| 99.50% | 488,921 | 74.603424% |
| 99.90% | 463,317 | 70.696564% |
| 99.99% | 446,065 | 68.064117% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.