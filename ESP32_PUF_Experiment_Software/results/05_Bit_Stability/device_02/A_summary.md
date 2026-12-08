# Analysis 05 — PUF-A Bit Stability

- Device: device_02
- Region: PUF-A
- Readings: 1,000
- Total bits: 655,360

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958916055 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102055550 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.499862320 |
| Median P(1) | 0.498000000 |
| Mean flip rate | 0.041083945 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 501,473 | 76.518707% |
| 99.50% | 486,482 | 74.231262% |
| 99.90% | 460,220 | 70.223999% |
| 99.99% | 442,746 | 67.557678% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.