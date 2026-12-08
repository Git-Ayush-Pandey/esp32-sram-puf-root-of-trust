# Analysis 05 — PUF-A Bit Stability

- Device: device_06
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.957312093 |
| Median stability | 1.000000000 |
| Standard deviation | 0.103555203 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.500207191 |
| Median P(1) | 0.502000000 |
| Mean flip rate | 0.042687907 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 494,541 | 75.460968% |
| 99.50% | 478,959 | 73.083344% |
| 99.90% | 451,948 | 68.961792% |
| 99.99% | 434,210 | 66.255188% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.