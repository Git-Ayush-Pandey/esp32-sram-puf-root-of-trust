# Analysis 06 — PUF-C Bit Bias / Cross-Device Uniformity

## Dataset

- Devices: 9
- Readings per device: 1,000
- Total bit positions: 131,072

## Cross-device P(1)

Mean P(1):
**0.500216**

Median P(1):
**0.500167**

Standard deviation of bit-wise mean P(1):
**0.162282**

## Cross-device variation

Mean per-bit cross-device standard deviation:
**0.437865**

Maximum:
**0.496904**

## Identical bits

Bits identical across all nine devices:
**19**

## Bias

Bits with |P(1) - 0.5| >= 0.01:
**126,608**

Bits with |P(1) - 0.5| >= 0.05:
**104,394**

Bits with |P(1) - 0.5| >= 0.10:
**70,745**

Bits with |P(1) - 0.5| >= 0.20:
**28,116**

## Entropy

Mean Shannon entropy:
**0.919276 bits**

Median Shannon entropy:
**0.962170 bits**

Bits with entropy >= 0.99:
**40,159**

Bits with entropy >= 0.95:
**71,845**

Bits with entropy >= 0.90:
**99,024**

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
