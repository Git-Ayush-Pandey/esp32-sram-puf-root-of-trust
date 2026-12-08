# Analysis 07 — Entropy / Min-Entropy

## Purpose

This analysis characterizes the entropy of the SRAM-PUF response.

Two different perspectives are evaluated:

1. Temporal entropy within each device across 1000 repeated
   measurements.
2. Cross-device entropy of each bit position across the nine
   ESP32 devices.

## Shannon Entropy

For a binary bit with P(1)=p:

H(p) = -p log2(p) - (1-p) log2(1-p)

The maximum is 1 bit when p=0.5.

## Min-Entropy

H_inf(p) = -log2(max(p, 1-p))

Min-entropy provides a more conservative measure because it
depends on the most likely outcome.

## Important Interpretation

High temporal entropy is not necessarily desirable for a PUF,
because a PUF must also be reproducible.

Therefore:

- Temporal stability/reliability is evaluated in Analysis 05.
- Cross-device variation is evaluated in Analysis 06 and Analysis 04.
- Final stable-bit selection is performed in Analysis 08.
- Filtered PUF quality is evaluated in Analysis 09.

The entropy values in this analysis must therefore not be
interpreted as the final cryptographically extractable key
length.
