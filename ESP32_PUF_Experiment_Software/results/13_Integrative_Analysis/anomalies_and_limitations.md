# ESP32 SRAM-PUF Anomalies, Limitations & Scientific Claims Audit

## 1. Anomalies and Discrepancies Audited

### 1.1 Device 02 PUF-C Recaptured Dataset Audit
- **Context:** During earlier preliminary testing, Device 02 exhibited anomalies in region C that required a recapture.
- **Audit Verification:** We verified all generated summaries and CSV files in `results/01` through `results/12`.
  - In Analysis 01: `device_02` has exactly 1,000 valid readings of size 81,920 bytes (A) and 16,384 bytes (C).
  - In Analysis 02: `device_02` PUF-C has $P(1) = 0.50235$ and $32.85\%$ variable bits.
  - In Analysis 03: `device_02` PUF-C intra HD is $5.8477\%$, fully aligned with the population mean of $5.8379\%$.
  - In Analysis 04: Cross-device comparisons involving `device_02` PUF-C range between $49.15\%$ and $49.97\%$.
- **Conclusion:** The dataset is fully consistent with the clean, recaptured data. No obsolete or corrupted runs exist in the frozen pipeline.

### 1.2 Device 06 Elevated Temporal Noise
- **Observation:** Device 06 exhibits the highest intra-device HD in both regions ($6.0344\%$ in PUF-A and $6.0680\%$ in PUF-C) compared to the population mean of $5.84\%$. It also has the highest percentage of variable bits ($33.74\%$ in A, $33.62\%$ in C).
- **Engineering Implication:** Device 06 represents a slightly noisier fabrication sample, likely due to subtle threshold voltage ($\Delta V_{\text{th}}$) matching variations in its SRAM arrays. Stable-bit selection successfully filters out this noise (achieving 0.00% BER at 99.99%).

### 1.3 Device 04 Elevated Temporal Standard Deviation
- **Observation:** In Analysis 03, while Device 04's mean intra HD is normal ($5.867\%$), its standard deviation is $\sigma = 1,677$ bits in PUF-A (versus $\approx 400 - 700$ bits in all other 8 devices) and $\sigma = 250$ bits in PUF-C (versus $\approx 104 - 147$ bits).
- **Engineering Implication:** Device 04 experiences occasional multi-bit burst flips across deep-sleep cycles, likely caused by subtle power-rail transient settling variations. Stable-bit filtering isolates and excludes these erratic bits.

### 1.4 Analysis 10 vs. Analysis 11 Genuine HD Differences
- **Observation:** For threshold 99.00% in PUF-A, Analysis 10 reports a genuine mean HD of $0.0865\%$, while Analysis 11 reports $0.1149\%$.
- **Audit Explanation:** This is **not an error or inconsistency**, but a direct consequence of different evaluation models:
  - **Analysis 10** evaluates **all-pairs intra-device distances** ($\binom{1000}{2} = 4,495,500$ pairs across 9 devices).
  - **Analysis 11** evaluates a **single-enrollment authentication protocol** where only `reading_0001` serves as the stored template and the remaining 999 readings are verified against it ($8,991$ total comparisons). Distances relative to a single fixed enrollment capture naturally exhibit minor reference bias relative to the symmetric all-pairs mean.

---

## 2. Scientific Claims Audit

### Claims We Can Defend (Supported by Rigorous Evidence)
1. **Measurable Hardware-Intrinsic Randomness:** ESP32 uninitialized SRAM power-up states exhibit genuine, physically unclonable device-specific fingerprints.
2. **High Spatial Uniqueness:** Across 72 million cross-device comparisons, inter-device Hamming distance averages $49.57\%$ in PUF-A and $49.60\%$ in PUF-C, demonstrating excellent chip distinguishing capability.
3. **Reproducibility through Stable-Bit Selection:** Selecting bits meeting temporal stability thresholds $\ge 99.00\%$ dramatically suppresses Bit Error Rate (BER) from $5.84\%$ down to $< 0.09\%$ (at 99.00%), $< 0.05\%$ (at 99.50%), $< 0.01\%$ (at 99.90%), and $0.000\%$ (at 99.99%) across 1,000 power cycles per device.
4. **Zero Observed Authentication Error:** Under tested laboratory conditions, threshold-based authentication across 8,991 genuine and 72,000 impostor attempts achieves an observed Equal Error Rate (EER) of $0.0000\%$ and an empirical ROC AUC of $1.0000$.
5. **Ample Entropy for Cryptographic Extraction:** At the 99.50% stability threshold, the combined PUF regions (A+C) yield **52,587 device-varying stable bits** (1.61x the 32,768 bits needed for a 4 KiB PUF key/response).

### Claims We Should NOT Make (Preventing Scientific Overreach)
1. **DO NOT Claim "Zero Error in Production / Real-World Deployment":** Zero observed errors among 9,000 readings in a controlled environment does NOT guarantee zero error across millions of chips under extreme environmental drift.
2. **DO NOT Claim "Guaranteed Mathematical Uniqueness for All ESP32 Devices Worldwide":** The empirical population evaluated comprises 9 physical chips. While the binomial inter-HD distribution matches physical PUF theory, population scaling requires testing hundreds of chips across diverse fabrication wafer lots.
3. **DO NOT Claim "Cryptographically Secure Key Generator is Complete":** The raw stable bits are not yet a cryptographic key. A key generation pipeline requires a formal Fuzzy Extractor (Syndrome/Helper Data error correction like BCH/Polar codes + universal hash entropy extraction) which has not yet been implemented in firmware.
4. **DO NOT Confuse Macroscopic Balance with Cryptographic Randomness:** The fact that overall $P(1) \approx 0.5003$ does not mean raw SRAM startup bits can be used directly as a random number generator without whitening or cryptographic hashing.

---

## 3. Experimental Limitations

1. **Cohort Size:** 9 physical devices tested. While statistically significant for initial characterization ($>72$ million comparisons), broader lot-to-lot process variation requires larger cohorts.
2. **Environmental Controls:** Testing was conducted under standard laboratory ambient temperature ($\approx 25^\circ\text{C}$) and nominal supply voltage ($V_{DD} = 3.3\text{V}$). Temperature swings ($-40^\circ\text{C}$ to $+85^\circ\text{C}$) and voltage droops were not experimentally swept in this phase.
3. **Aging & Wear:** Long-term silicon degradation (Negative Bias Temperature Instability - NBTI, Hot Carrier Injection - HCI) over multi-year periods was not modeled.
4. **Simulation vs. Deployed Cryptosystem:** Authentication was evaluated via post-processing distance simulation on captured binaries, rather than an on-chip interactive challenge-response cryptographic handshake.
