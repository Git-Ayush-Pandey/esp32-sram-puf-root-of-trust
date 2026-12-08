# Analysis 10 — Filtered PUF Characterization

## PUF-C

### Stability threshold

99.50%

### Selected bits

8,904

Percentage of original bit positions:

6.7932%

## Intra-device / Genuine

Mean HD:

3.7586 bits

Mean HD:

0.042212%

Median HD:

0.044924%

## Inter-device / Impostor

Mean HD:

4369.9474 bits

Mean HD:

49.078475%

Median HD:

49.056604%

## Separation

Impostor mean − genuine mean:

49.036263 percentage points

Impostor/genuine ratio:

1162.6593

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
