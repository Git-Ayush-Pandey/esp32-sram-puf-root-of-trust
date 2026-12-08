# Analysis 10 — Filtered PUF Characterization

## PUF-A

### Stability threshold

99.90%

### Selected bits

26,573

Percentage of original bit positions:

4.0547%

## Intra-device / Genuine

Mean HD:

2.0684 bits

Mean HD:

0.007784%

Median HD:

0.007526%

## Inter-device / Impostor

Mean HD:

13083.0762 bits

Mean HD:

49.234472%

Median HD:

49.008392%

## Separation

Impostor mean − genuine mean:

49.226688 percentage points

Impostor/genuine ratio:

6325.0798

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
