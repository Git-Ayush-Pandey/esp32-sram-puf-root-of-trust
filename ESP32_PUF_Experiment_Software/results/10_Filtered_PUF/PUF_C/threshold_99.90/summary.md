# Analysis 10 — Filtered PUF Characterization

## PUF-C

### Stability threshold

99.90%

### Selected bits

5,373

Percentage of original bit positions:

4.0993%

## Intra-device / Genuine

Mean HD:

0.4298 bits

Mean HD:

0.007999%

Median HD:

0.000000%

## Inter-device / Impostor

Mean HD:

2637.2843 bits

Mean HD:

49.084018%

Median HD:

49.143867%

## Separation

Impostor mean − genuine mean:

49.076019 percentage points

Impostor/genuine ratio:

6136.3905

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
