# Analysis 05 — PUF-C Bit Stability

- Device: device_07
- Region: PUF-C
- Readings: 1,000
- Total bits: 131,072

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.959565170 |
| Median stability | 1.000000000 |
| Standard deviation | 0.101260493 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.500764877 |
| Median P(1) | 0.508000000 |
| Mean flip rate | 0.040434830 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 100,809 | 76.911163% |
| 99.50% | 97,917 | 74.704742% |
| 99.90% | 92,799 | 70.800018% |
| 99.99% | 89,320 | 68.145752% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.