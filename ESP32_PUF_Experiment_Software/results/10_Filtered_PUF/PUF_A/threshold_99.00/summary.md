# Analysis 10 — Filtered PUF Characterization

## PUF-A

### Stability threshold

99.00%

### Selected bits

57,658

Percentage of original bit positions:

8.7979%

## Intra-device / Genuine

Mean HD:

49.8794 bits

Mean HD:

0.086509%

Median HD:

0.084984%

## Inter-device / Impostor

Mean HD:

28411.9221 bits

Mean HD:

49.276635%

Median HD:

49.134552%

## Separation

Impostor mean − genuine mean:

49.190126 percentage points

Impostor/genuine ratio:

569.6119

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
