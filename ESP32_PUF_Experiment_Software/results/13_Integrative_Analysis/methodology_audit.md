# ESP32 SRAM-PUF Methodology & Algorithmic Audit

## 1. Executive Audit Summary

Every script in `ESP32_PUF_Experiment_Software/analysis/` was subjected to an algorithmic and mathematical audit. The statistical formulas, data structures, lookup operations, and boundary conditions were evaluated against hardware security and physical unclonable function standards.

---

## 2. Component-by-Component Algorithmic Audit

### 2.1 Bit Conversion and Memory Layout
- **Implementation:** `np.unpackbits(data, axis=1, bitorder="big")`.
- **Audit Finding:** Correct and robust. Bit ordering is big-endian (`bitorder="big"`), mapping byte `0x80` to `[1, 0, 0, 0, 0, 0, 0, 0]`.
- **Memory Boundaries:**
  - `PUF_A`: 0x3FFC71F8 to 0x3FFDB1F8 (81,920 bytes = 655,360 bits).
  - `PUF_C`: 0x3FFB9A20 to 0x3FFBDA20 (16,384 bytes = 131,072 bits).
  - Total Memory: 98,304 bytes (96 KiB = 786,432 bits).

### 2.2 Hamming Distance Calculation
- **Implementation:**
  ```python
  BIT_COUNTS = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)
  xor_data = np.bitwise_xor(readings_a, readings_b)
  hd = BIT_COUNTS[xor_data].sum(axis=1, dtype=np.uint32)
  ```
- **Audit Finding:** Mathematically exact. The 256-entry lookup table avoids slow bitwise iteration and eliminates floating-point rounding errors.

### 2.3 Intra-Device Hamming Distance Methodology (Analysis 03)
- **Comparison Space:** Exhaustive all-pairs comparison within each device:
  $$\binom{N}{2} = \frac{1000 \times 999}{2} = 499,500 \text{ comparisons per device per region}$$
  Total comparisons: $9 \times 499,500 = 4,495,500$ pairwise evaluations per region ($8,991,000$ total for A+C).
- **Normalized Metric:**
  $$\text{HD}_{\text{intra, norm}} = \frac{\text{HD}_{\text{bits}}}{\text{Total Bits}} \times 100\%$$
- **Audit Finding:** Sound and exhaustive. By analyzing all $\binom{1000}{2}$ pairs rather than only consecutive pairs or distance to a single arbitrary reference, it accurately captures temporal drift, random noise, and cyclic state fluctuations.

### 2.4 Inter-Device Hamming Distance Methodology (Analysis 04)
- **Comparison Space:** Exhaustive cross-device comparisons for all 36 unique pairs $\binom{9}{2}$:
  $$\text{Comparisons per pair} = 1000 \times 1000 = 1,000,000$$
  $$\text{Total comparisons per region} = 36 \times 1,000,000 = 36,000,000$$
  $$\text{Grand total (PUF-A + PUF-C)} = 72,000,000 \text{ pairwise comparisons}$$
- **Audit Finding:** High statistical power. Captures complete spatial cross-correlation across all chips and power cycles.

### 2.5 Bit Stability Formulation (Analyses 05 & 08)
- **Stability Definition:**
  $$S_i = \max(P_i(1), 1 - P_i(1)) = \max(P_i(1), P_i(0))$$
  Where $P_i(1) = \frac{1}{K} \sum_{k=1}^K b_{i,k}$ across $K=1000$ readings.
  - $S_i = 1.0 \implies$ perfectly stable (always 0 or always 1).
  - $S_i = 0.5 \implies$ maximally noisy / random.
- **Audit Finding:** Standard PUF formulation. Avoids bias towards '1' or '0'.

### 2.6 Entropy Formulations (Analysis 07)
- **Shannon Entropy:**
  $$H(p) = -p \log_2(p) - (1-p) \log_2(1-p)$$
  Safe handling: $H(0) = 0, H(1) = 0$.
- **Min-Entropy (Worst-case predictability):**
  $$H_\infty(p) = -\log_2(\max(p, 1-p)) = -\log_2(S_i)$$
- **Audit Finding:** Mathematically sound. Analysis 07 explicitly distinguishes temporal noise entropy from spatial device-identifying entropy, preventing false claims of cryptographic extraction without a hash/extractor.

### 2.7 Population Bit-State & Mask Generation (Analyses 08 & 09)
- **Intersection Mask Formulation:**
  $$\text{Mask}_T(i) = \bigwedge_{d=1}^9 \left( S_{i,d} \ge T \right)$$
  Bit $i$ is selected if and only if its stability $S_{i,d}$ satisfies threshold $T$ on **every single one of the 9 devices**.
- **Device-Varying vs. Common-Identical Separation:**
  $$\text{Common Identical} = \left\{ i \in \text{Mask}_T \mid \max_d(M_{i,d}) == \min_d(M_{i,d}) \right\}$$
  $$\text{Device Varying} = \left\{ i \in \text{Mask}_T \mid \max_d(M_{i,d}) \ne \min_d(M_{i,d}) \right\}$$
  Where $M_{i,d} = \mathbb{I}(P_{i,d}(1) \ge 0.5)$.
- **Audit Finding:** Highly rigorous. Isolates bits that are stable across all chips while distinguishing useless manufacturing-constant bits from entropy-bearing, chip-discriminating bits.

### 2.8 Filtered Response Characterization (Analysis 10)
- **Input:** Raw binary arrays masked with `Mask_T`.
- **Computation:** Exhaustive $4,495,500$ intra-device pairs and $36,000,000$ inter-device pairs computed directly on the filtered bitstreams (not on majority votes).
- **Audit Finding:** Verifies real-world raw operation under the selected mask.

### 2.9 Authentication Simulation Methodology (Analysis 11)
- **Enrollment Protocol:**
  - `reading_0001` of each device is set as the stored enrollment template $R_{\text{enroll}, d}$.
  - **Genuine Verification Attempts:** Remaining 999 readings ($reading\_0002 \dots reading\_1000$) compared against $R_{\text{enroll}, d}$.
    $$\text{Total Genuine Comparisons} = 9 \times 999 = 8,991$$
  - **Impostor Verification Attempts:** All 1,000 readings of all other 8 devices compared against $R_{\text{enroll}, d}$.
    $$\text{Total Impostor Comparisons} = 9 \times 8 \times 1000 = 72,000$$
- **Decision Rule:**
  $$\text{Decision}(R_{\text{attempt}}, R_{\text{enroll}}) = \begin{cases} \text{ACCEPT (Genuine)} & \text{if } \text{HD}(R_{\text{attempt}}, R_{\text{enroll}}) \le \tau \\ \text{REJECT (Impostor)} & \text{if } \text{HD}(R_{\text{attempt}}, R_{\text{enroll}}) > \tau \end{cases}$$
- **ROC and AUC Integration:**
  - True Positive Rate (TPR) = $1 - \text{FRR}$.
  - False Acceptance Rate (FAR).
  - Explicit inclusion of theoretical endpoint $(0,0)$ ensured monotonic non-decreasing integration.
  - Trapezoidal integration via `np.trapezoid(tpr_values, far_values)` produces valid mathematical AUC.
- **Audit Finding:** The single-enrollment protocol is realistic and matches standard biometric/PUF enrollment models.

### 2.10 Summary & Consistency Verification (Analysis 12)
- **Consistency Logic:** Re-reads upstream JSON summaries and cross-checks device counts, reading counts, bit counts per region, and candidate threshold sets.
- **Audit Finding:** Correctly identifies metadata alignment across all 11 prior stages. Properly flags that cryptographic content hashing (dataset_id propagation) is not yet built into early stages.
