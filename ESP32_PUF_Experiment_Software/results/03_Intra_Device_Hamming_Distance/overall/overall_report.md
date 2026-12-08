# Analysis 03 — Exhaustive Intra-Device Hamming Distance

- Devices: 9
- Readings/device: 1,000
- Pairs/device/region: 499,500
- Total pairs/region: 4,495,500
- Total A + C pairs: 8,991,000

## Device Summary

| Device | A Mean HD (%) | A Median (%) | C Mean HD (%) | C Median (%) |
|---|---:|---:|---:|---:|
| device_01 | 5.866216 | 5.873108 | 5.776926 | 5.780792 |
| device_02 | 5.801949 | 5.783691 | 5.847711 | 5.835724 |
| device_03 | 5.719312 | 5.732880 | 5.787200 | 5.794525 |
| device_04 | 5.867138 | 5.894318 | 5.866054 | 5.878448 |
| device_05 | 5.827916 | 5.826721 | 5.821894 | 5.821228 |
| device_06 | 6.034432 | 6.025391 | 6.068027 | 6.060028 |
| device_07 | 5.690076 | 5.687561 | 5.714964 | 5.711365 |
| device_08 | 5.890953 | 5.881958 | 5.834759 | 5.828094 |
| device_09 | 5.871097 | 5.875092 | 5.823594 | 5.825806 |

## Method

Every unique pair of repeated readings from the same physical device was compared.

For N readings, the number of unique pairs is:

C(N,2) = N(N-1)/2

For 1000 readings this gives 499,500 pairs per device per region.

The resulting intra-device distribution measures repeatability/reliability of the SRAM response.

Inter-device uniqueness is evaluated separately in Analysis 04.