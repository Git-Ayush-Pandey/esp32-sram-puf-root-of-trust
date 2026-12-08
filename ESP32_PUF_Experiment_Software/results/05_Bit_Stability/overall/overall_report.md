# Analysis 05 — Bit Stability

## Method

For every bit position, the probability of observing 1 across 1000 readings was calculated.

Bit stability is defined as max(P(1), 1-P(1)).

- Devices: 9
- Readings/device: 1,000

## Device Summary

| Device | A Mean Stability | C Mean Stability | A Mean P(1) | C Mean P(1) |
|---|---:|---:|---:|---:|
| device_01 | 0.958426218 | 0.959178368 | 0.499032977 | 0.499845100 |
| device_02 | 0.958916055 | 0.958644531 | 0.499862320 | 0.502351181 |
| device_03 | 0.959529797 | 0.958998779 | 0.501262189 | 0.498572067 |
| device_04 | 0.958401282 | 0.958414337 | 0.499952844 | 0.500773193 |
| device_05 | 0.958754318 | 0.958761330 | 0.499878284 | 0.498192223 |
| device_06 | 0.957312093 | 0.957005203 | 0.500207191 | 0.500108795 |
| device_07 | 0.959753674 | 0.959565170 | 0.501548044 | 0.500764877 |
| device_08 | 0.958277737 | 0.958760612 | 0.500909122 | 0.499767723 |
| device_09 | 0.958437477 | 0.958813896 | 0.500318523 | 0.501564674 |

## Interpretation

High bit stability indicates that an SRAM cell consistently produces the same response across repeated measurements.

Stable bits are candidates for later PUF response extraction, but stability alone does not demonstrate uniqueness between different devices.