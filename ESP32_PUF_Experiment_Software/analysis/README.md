# ESP32 SRAM-PUF — Corrected Analysis 08–12

Corrections:
- Analysis 08: complete threshold-specific population classification.
- Analysis 09: stable-bit candidate generation unchanged.
- Analysis 10: Analysis-09 mask path and exhaustive filtered HD unchanged.
- Analysis 11: mathematically complete ROC with reject-all (0,0) endpoint;
  np.trapezoid; no abs(AUC); authentication experiment unchanged.
- Analysis 12: all required Analysis 01–11 artifacts must exist;
  missing artifacts produce NOT_READY.

Scientific methodology is unchanged:
9 devices, 1000 readings/device, PUF-A 80 KiB, PUF-C 16 KiB,
99/99.5/99.9/99.99% candidates, exhaustive HD, no sampling,
no approximation, no Region B, no automatic final threshold selection.

Final workflow after Device-02 PUF-C recapture:
clear old results/01_* through results/11_* (after backup if desired),
freeze data_v2, run 01–03, run 04 in Colab with the original
byte-wise XOR + 256-entry byte-popcount method, copy 04 back,
then run 05–12.
