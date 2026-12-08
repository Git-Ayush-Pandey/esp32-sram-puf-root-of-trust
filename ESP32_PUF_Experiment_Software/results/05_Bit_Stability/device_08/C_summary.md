# Analysis 05 — PUF-C Bit Stability

- Device: device_08
- Region: PUF-C
- Readings: 1,000
- Total bits: 131,072

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958760612 |
| Median stability | 1.000000000 |
| Standard deviation | 0.101951736 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.499767723 |
| Median P(1) | 0.497000000 |
| Mean flip rate | 0.041239388 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 100,005 | 76.297760% |
| 99.50% | 96,923 | 73.946381% |
| 99.90% | 91,548 | 69.845581% |
| 99.99% | 88,072 | 67.193604% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.