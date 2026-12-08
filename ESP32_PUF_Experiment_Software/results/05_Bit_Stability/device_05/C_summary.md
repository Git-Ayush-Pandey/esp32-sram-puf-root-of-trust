# Analysis 05 — PUF-C Bit Stability

- Device: device_05
- Region: PUF-C
- Readings: 1,000
- Total bits: 131,072

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.958761330 |
| Median stability | 1.000000000 |
| Standard deviation | 0.102263207 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.498192223 |
| Median P(1) | 0.484000000 |
| Mean flip rate | 0.041238670 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 100,171 | 76.424408% |
| 99.50% | 97,161 | 74.127960% |
| 99.90% | 92,026 | 70.210266% |
| 99.99% | 88,640 | 67.626953% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.