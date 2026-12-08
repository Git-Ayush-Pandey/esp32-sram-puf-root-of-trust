# Analysis 10 — Filtered PUF Characterization

## PUF-A

### Stability threshold

99.99%

### Selected bits

18,639

Percentage of original bit positions:

2.8441%

## Intra-device / Genuine

Mean HD:

0.0000 bits

Mean HD:

0.000000%

Median HD:

0.000000%

## Inter-device / Impostor

Mean HD:

9166.3889 bits

Mean HD:

49.178544%

Median HD:

49.026235%

## Separation

Impostor mean − genuine mean:

49.178544 percentage points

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
