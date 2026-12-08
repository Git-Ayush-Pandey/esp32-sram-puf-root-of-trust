# Analysis 10 — Filtered PUF Characterization

## PUF-A

### Stability threshold

99.50%

### Selected bits

44,006

Percentage of original bit positions:

6.7148%

## Intra-device / Genuine

Mean HD:

18.3766 bits

Mean HD:

0.041759%

Median HD:

0.040904%

## Inter-device / Impostor

Mean HD:

21671.6418 bits

Mean HD:

49.247016%

Median HD:

49.141026%

## Separation

Impostor mean − genuine mean:

49.205256 percentage points

Impostor/genuine ratio:

1179.3050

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
