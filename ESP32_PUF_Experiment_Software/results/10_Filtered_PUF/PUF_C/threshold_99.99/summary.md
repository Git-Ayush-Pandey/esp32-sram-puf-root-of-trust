# Analysis 10 — Filtered PUF Characterization

## PUF-C

### Stability threshold

99.99%

### Selected bits

3,728

Percentage of original bit positions:

2.8442%

## Intra-device / Genuine

Mean HD:

0.0000 bits

Mean HD:

0.000000%

Median HD:

0.000000%

## Inter-device / Impostor

Mean HD:

1830.2222 bits

Mean HD:

49.093944%

Median HD:

49.168455%

## Separation

Impostor mean − genuine mean:

49.093944 percentage points

Impostor/genuine ratio:

inf

## Interpretation

The filtered responses are evaluated using the actual raw
measurements after applying the common stable-bit mask.

The goal is to determine whether increasing the stability
threshold improves genuine-response reliability while retaining
approximately 50% inter-device separation.

No final threshold is selected in this analysis alone.

Final selection should also consider:

- FAR
- FRR
- EER
- ROC/AUC
- required authentication response length
- behavior across all nine devices
