# Analysis 05 — PUF-A Bit Stability

- Device: device_07
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.959753674 |
| Median stability | 1.000000000 |
| Standard deviation | 0.101018033 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.501548044 |
| Median P(1) | 0.511000000 |
| Mean flip rate | 0.040246326 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 504,282 | 76.947327% |
| 99.50% | 489,461 | 74.685822% |
| 99.90% | 463,701 | 70.755157% |
| 99.99% | 446,538 | 68.136292% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.