# Analysis 10 — Filtered PUF Characterization

## PUF-C

### Stability threshold

99.00%

### Selected bits

11,652

Percentage of original bit positions:

8.8898%

## Intra-device / Genuine

Mean HD:

10.0233 bits

Mean HD:

0.086022%

Median HD:

0.085822%

## Inter-device / Impostor

Mean HD:

5727.1007 bits

Mean HD:

49.151225%

Median HD:

49.158943%

## Separation

Impostor mean − genuine mean:

49.065203 percentage points

Impostor/genuine ratio:

571.3771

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
