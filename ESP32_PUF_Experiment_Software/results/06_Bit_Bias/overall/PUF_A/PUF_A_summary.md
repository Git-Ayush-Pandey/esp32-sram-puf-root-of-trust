# Analysis 06 — PUF-A Bit Bias / Cross-Device Uniformity

## Dataset

- Devices: 9
- Readings per device: 1,000
- Total bit positions: 655,360

## Cross-device P(1)

Mean P(1):
**0.500330**

Median P(1):
**0.500667**

Standard deviation of bit-wise mean P(1):
**0.162680**

## Cross-device variation

Mean per-bit cross-device standard deviation:
**0.437668**

Maximum:
**0.496904**

## Identical bits

Bits identical across all nine devices:
**114**

## Bias

Bits with |P(1) - 0.5| >= 0.01:
**632,173**

Bits with |P(1) - 0.5| >= 0.05:
**522,404**

Bits with |P(1) - 0.5| >= 0.10:
**354,700**

Bits with |P(1) - 0.5| >= 0.20:
**140,793**

## Entropy

Mean Shannon entropy:
**0.918849 bits**

Median Shannon entropy:
**0.961797 bits**

Bits with entropy >= 0.99:
**200,128**

Bits with entropy >= 0.95:
**358,027**

Bits with entropy >= 0.90:
**495,428**

## Interpretation

This analysis characterizes the behavior of the same bit positions
across the nine ESP32 devices.

High stability within a device does not guarantee uniqueness between
devices. Therefore, cross-device variation is examined independently.

The results should be interpreted together with:

- Analysis 05 — Bit Stability / Reliability
- Analysis 04 — Inter-Device Hamming Distance
- Analysis 08 — Stable-Bit Selection

No final PUF-bit selection is performed here.
