# Analysis 09 — Stable-Bit Selection

## Region

PUF-A

## Dataset

- Devices: 9
- Readings per device: 1,000
- Total bit positions: 655,360

## Thresholds evaluated

- 99.00%
- 99.50%
- 99.90%
- 99.99%

## Purpose

The purpose of this analysis is to generate candidate stable-bit
sets using multiple reliability thresholds.

A final threshold is deliberately NOT selected here.

## Important distinction

A bit can be:

- highly stable within each device, but identical across devices;
- highly stable and different between devices;
- unstable within a device;
- or both unstable and non-discriminating.

Therefore, stability alone cannot determine the final PUF mask.

## Final selection

The final operating point should be selected only after considering:

1. Within-device reliability
2. Inter-device Hamming distance
3. Cross-device uniqueness
4. Entropy/min-entropy
5. Number of usable bits
6. Authentication FAR/FRR/EER

Analysis 10 (Filtered PUF Characterization) applies these candidate
masks to the actual raw readings, and Analysis 11 (Authentication
Simulation) evaluates FAR/FRR/EER/ROC on the filtered responses.
