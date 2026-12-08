# Analysis 04 — Inter-Device Hamming Distance

- Devices: 9
- Unique device pairs: 36
- Readings/device: 1,000
- Comparisons/device pair/region: 1,000,000
- Total comparisons/region: 36,000,000
- Total A + C comparisons: 72,000,000

## Combined Statistics

| Region | Mean HD (%) | Median (%) | Std (%) | Min (%) | Max (%) |
|---|---:|---:|---:|---:|---:|
| PUF-A | 49.566027 | 49.523163 | 0.398385 | 48.481293 | 50.366669 |
| PUF-C | 49.595515 | 49.584198 | 0.330634 | 48.685455 | 50.533295 |

## Device-Pair Results

| Pair | A Mean HD (%) | C Mean HD (%) |
|---|---:|---:|
| device_01 vs device_02 | 49.565926 | 49.777825 |
| device_01 vs device_03 | 49.494312 | 49.614434 |
| device_01 vs device_04 | 49.630126 | 49.816369 |
| device_01 vs device_05 | 49.677177 | 49.640143 |
| device_01 vs device_06 | 49.838545 | 49.907500 |
| device_01 vs device_07 | 49.722122 | 49.657510 |
| device_01 vs device_08 | 50.175088 | 50.131641 |
| device_01 vs device_09 | 49.677469 | 49.839460 |
| device_02 vs device_03 | 48.640275 | 49.236852 |
| device_02 vs device_04 | 49.250963 | 49.250588 |
| device_02 vs device_05 | 49.171381 | 49.292279 |
| device_02 vs device_06 | 49.408355 | 49.416040 |
| device_02 vs device_07 | 48.971963 | 49.157003 |
| device_02 vs device_08 | 50.168763 | 49.972156 |
| device_02 vs device_09 | 49.001124 | 49.152883 |
| device_03 vs device_04 | 49.272872 | 49.422559 |
| device_03 vs device_05 | 49.097537 | 49.001693 |
| device_03 vs device_06 | 49.412447 | 49.268181 |
| device_03 vs device_07 | 49.074955 | 49.031336 |
| device_03 vs device_08 | 50.172049 | 50.120101 |
| device_03 vs device_09 | 49.226184 | 49.307590 |
| device_04 vs device_05 | 49.488453 | 49.357459 |
| device_04 vs device_06 | 49.683966 | 49.626830 |
| device_04 vs device_07 | 49.372507 | 49.532769 |
| device_04 vs device_08 | 50.115227 | 50.054457 |
| device_04 vs device_09 | 49.438247 | 49.595799 |
| device_05 vs device_06 | 49.739003 | 49.468869 |
| device_05 vs device_07 | 49.350450 | 49.348335 |
| device_05 vs device_08 | 50.155446 | 50.035645 |
| device_05 vs device_09 | 49.355119 | 49.580288 |
| device_06 vs device_07 | 49.548259 | 49.472175 |
| device_06 vs device_08 | 50.172856 | 49.951682 |
| device_06 vs device_09 | 49.593584 | 49.796203 |
| device_07 vs device_08 | 50.217352 | 49.761770 |
| device_07 vs device_09 | 49.395936 | 49.592325 |
| device_08 vs device_09 | 50.100931 | 50.249798 |

## Interpretation

Inter-device Hamming distance measures uniqueness between physically different ESP32 devices.

For an ideal unbiased PUF, the normalized inter-device Hamming distance should approach 50%.

The most important comparison is the separation between the intra-device distribution from Analysis 03 and the inter-device distribution from this analysis.