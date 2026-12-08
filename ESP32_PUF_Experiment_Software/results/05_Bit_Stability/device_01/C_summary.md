# Analysis 05 — PUF-C Bit Stability

- Device: device_01
- Region: PUF-C
- Readings: 1,000
- Total bits: 131,072

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.959178368 |
| Median stability | 1.000000000 |
| Standard deviation | 0.101486739 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.499845100 |
| Median P(1) | 0.500000000 |
| Mean flip rate | 0.040821632 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 100,284 | 76.510620% |
| 99.50% | 97,277 | 74.216461% |
| 99.90% | 92,112 | 70.275879% |
| 99.99% | 88,582 | 67.582703% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.