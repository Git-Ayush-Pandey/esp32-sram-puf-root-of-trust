# Analysis 05 — PUF-C Bit Stability

- Device: device_06
- Region: PUF-C
- Readings: 1,000
- Total bits: 131,072

## Stability Statistics

| Metric | Value |
|---|---:|
| Mean stability | 0.957005203 |
| Median stability | 1.000000000 |
| Standard deviation | 0.104098667 |
| Minimum stability | 0.500000000 |
| Maximum stability | 1.000000000 |
| Mean P(1) | 0.500108795 |
| Median P(1) | 0.499000000 |
| Mean flip rate | 0.042994797 |

## Stability Thresholds

| Threshold | Stable Bits | Percentage |
|---:|---:|---:|
| 99.00% | 99,004 | 75.534058% |
| 99.50% | 95,944 | 73.199463% |
| 99.90% | 90,554 | 69.087219% |
| 99.99% | 87,009 | 66.382599% |

## Interpretation

Bit stability measures how consistently each SRAM cell produces the same value across repeated measurements.

A stability value of 1.0 indicates that the bit never changed across the 1000 readings.

A stability value of 0.5 indicates that the bit changed approximately equally between 0 and 1.

High stability is necessary for reliable PUF authentication, but stability alone does not establish inter-device uniqueness.