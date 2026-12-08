# Analysis 10 — Filtered PUF Characterization

This analysis evaluates actual raw SRAM responses after
applying common stable-bit masks generated in Analysis 08.

No final threshold is selected automatically.

## Threshold comparison

| Region | Threshold | Selected Bits | Genuine Mean HD % | Impostor Mean HD % | Separation |
|---|---:|---:|---:|---:|---:|
| PUF-A | 99.00% | 57,658 | 0.086509 | 49.276635 | 49.190126 |
| PUF-A | 99.50% | 44,006 | 0.041759 | 49.247016 | 49.205256 |
| PUF-A | 99.90% | 26,573 | 0.007784 | 49.234472 | 49.226688 |
| PUF-A | 99.99% | 18,639 | 0.000000 | 49.178544 | 49.178544 |
| PUF-C | 99.00% | 11,652 | 0.086022 | 49.151225 | 49.065203 |
| PUF-C | 99.50% | 8,904 | 0.042212 | 49.078475 | 49.036263 |
| PUF-C | 99.90% | 5,373 | 0.007999 | 49.084018 | 49.076019 |
| PUF-C | 99.99% | 3,728 | 0.000000 | 49.093944 | 49.093944 |

## Interpretation

The desired filtered PUF behavior is:

- Low genuine/intra-device Hamming distance.
- Approximately 50% impostor/inter-device Hamming distance.
- Clear separation between genuine and impostor distributions.
- Sufficient number of usable bits.

The final authentication threshold and stable-bit operating
point are determined only after authentication analysis.