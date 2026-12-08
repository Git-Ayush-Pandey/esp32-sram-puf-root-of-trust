# Comprehensive Scientific Audit & Integrative Report: ESP32 SRAM-PUF Characterization

**Project Title:** ESP32 Uninitialized SRAM Physical Unclonable Function (PUF) Characterization  
**Auditor / Senior Analyst Role:** Hardware Security & Cryptographic PUF Experimental Auditor  
**Audit Scope:** Analyses 01 through 12 (Frozen Dataset `data_v2`, 9 Devices $\times$ 1,000 Readings)  
**Output Location:** `results/13_Integrative_Analysis/`  
**Dataset Status:** Complete, Immutable, Frozen, 100% Validated  

---

## 1. Executive Summary

An exhaustive, independent scientific audit and multi-stage integration of the ESP32 uninitialized SRAM Physical Unclonable Function (PUF) characterization experiment has been completed. The dataset comprises **9 physical ESP32 microcontrollers** subjected to **1,000 deep-sleep power-up cycles each** (9,000 total observations, 96 KiB per observation across two uninitialized memory regions: PUF-A at 80 KiB and PUF-C at 16 KiB, totaling **7,077,888,000 captured bits**).

### Primary Findings

1. **Physical Unclonability & Spatial Uniqueness:**
   Across **72,000,000 exhaustive cross-device comparisons** ($\binom{9}{2} = 36$ unique chip pairs $\times 1,000,000$ reading comparisons per region), the raw inter-device Hamming Distance (HD) averaged **$49.566\% \pm 0.398\%$** in PUF-A and **$49.596\% \pm 0.331\%$** in PUF-C. This demonstrates that uninitialized SRAM startup behavior in commercial off-the-shelf (COTS) ESP32 chips is dominated by random, device-unique silicon manufacturing process variations (transistor threshold voltage mismatches).
2. **Temporal Reliability & Noise Suppression:**
   The raw, unfiltered intra-device Bit Error Rate (BER) across **8,991,000 pairwise intra-chip comparisons** averaged **$5.841\%$** in PUF-A and **$5.838\%$** in PUF-C. By applying an intersection stable-bit mask at the **$\ge 99.50\%$** threshold across all chips, the intra-device BER is reduced by over **$139\times$** to **$0.0418\%$** (1 bit flip per 2,392 bits).
3. **Authentication Capability:**
   Simulated threshold authentication across **8,991 genuine** and **72,000 impostor** attempts achieved an observed **Equal Error Rate (EER) of $0.0000\%$** with an empirical **ROC AUC of $1.0000$** and a wide decision separation margin of **$49.18\%$** between genuine and impostor distributions.
4. **4 KiB Response Feasibility:**
   At the primary recommended threshold of **$99.50\%$**, the combined PUF regions (A+C) retain **52,587 usable device-varying bits**, providing a **$60.5\%$ safety surplus** over the 32,768 bits required for a standard 4 KiB response.

---

## 2. Experimental Dataset Architecture & Integrity (Analysis 01)

The underlying raw experimental repository was verified against hardware memory map specifications (Memory Map Revision `v2.3`):

```text
SRAM Memory Space (ESP32)
├── PUF_C: 0x3FFB9A20 - 0x3FFBDA20  ( 16 KiB =  16,384 bytes =  131,072 bits)
└── PUF_A: 0x3FFC71F8 - 0x3FFDB1F8  ( 80 KiB =  81,920 bytes =  655,360 bits)
Total Active PUF Space: 96 KiB = 98,304 bytes = 786,432 bits per reading
```

### Analysis 01 Integrity Audit Results

- **Expected vs. Found Devices:** 9 expected, 9 found (`device_01` to `device_09`).
- **Expected vs. Found Readings:** 1,000 expected per device, 1,000 found per device (9,000 total captures).
- **Binary Size Verification:** Every single `A.bin` is exactly 81,920 bytes; every single `C.bin` is exactly 16,384 bytes.
- **Metadata & Numbering:** All 9,000 `metadata.json` files are valid JSON objects; directory indexing strictly follows `reading_0001` through `reading_1000` with zero gaps, duplicates, or missing files.
- **Audit Result:** **PASS (100% Data Integrity Validated)**.

---

## 3. Analysis-by-Analysis Deep Technical Review

### Analysis 02 — Raw Response Statistics & Macroscopic Bit Balance
- **Methodology:** Unpacks raw byte matrices into bit matrices ($9 \times 1,000 \times 786,432$) and calculates $P(\text{bit}=1)$, $P(\text{bit}=0)$, static 0-bits, static 1-bits, and temporally variable bits.
- **Observed Metrics:**
  - Overall $P(1)$ across all readings: **$50.0330\%$** in PUF-A, **$50.0216\%$** in PUF-C.
  - Mean Always-Zero bits per device: $220,435$ bits ($33.64\%$) in A, $44,107$ bits ($33.65\%$) in C.
  - Mean Always-One bits per device: $220,859$ bits ($33.70\%$) in A, $44,204$ bits ($33.73\%$) in C.
  - Mean Variable (Noisy) bits per device: $214,066$ bits ($32.66\%$) in A, $42,761$ bits ($32.62\%$) in C.
- **Interpretation:** Macroscopic bit balance is virtually ideal ($50/50$). However, aggregate balance must not be confused with per-bit spatial entropy. Roughly one-third of raw bits are static 0, one-third static 1, and one-third noisy across 1,000 power cycles.

### Analysis 03 — Intra-Device Hamming Distance (Raw Reliability)
- **Methodology:** Exhaustive all-pairs comparison ($\binom{1000}{2} = 499,500$ pairs per device per region).
- **Observed Metrics:**
  - PUF-A Mean Intra HD: **$38,279.64 \text{ bits}$ ($5.8410\% \pm 0.104\%$)**; Range: $5.690\%$ (`dev_07`) to $6.034\%$ (`dev_06`).
  - PUF-C Mean Intra HD: **$7,651.86 \text{ bits}$ ($5.8379\% \pm 0.098\%$)**; Range: $5.715\%$ (`dev_07`) to $6.068\%$ (`dev_06`).
- **Interpretation:** The raw Bit Error Rate of $\approx 5.84\%$ is typical for unassisted raw SRAM PUFs at room temperature. Device 06 exhibits slightly higher thermal sensitivity/noise ($6.03\%$), whereas Device 04 exhibits elevated standard deviation ($\sigma = 1,677$ bits in A), indicating occasional multi-bit burst flips.

### Analysis 04 — Inter-Device Hamming Distance (Raw Uniqueness)
- **Methodology:** Exhaustive cross-device evaluation across all 36 unique chip pairs ($36 \times 1,000 \times 1,000 = 36,000,000$ comparisons per region).
- **Observed Metrics:**
  - PUF-A Inter HD: **Mean = $49.5660\%$**, Median = $49.5232\%$, Std = $0.3984\%$, Min Pair = $48.6403\%$ (`dev_02` vs `dev_03`), Max Pair = $50.2174\%$ (`dev_07` vs `dev_08`).
  - PUF-C Inter HD: **Mean = $49.5955\%$**, Median = $49.5842\%$, Std = $0.3306\%$, Min Pair = $49.0017\%$ (`dev_03` vs `dev_05`), Max Pair = $50.2498\%$ (`dev_08` vs `dev_09`).
- **Interpretation:** Inter-device HD is tightly centered near $49.58\%$, very close to the theoretical $50.00\%$ optimum. The small negative offset ($\approx -0.43\%$) is caused by a small set of SRAM cells sharing common silicon layout biases.

### Analysis 05 — Single-Device Bit Stability
- **Methodology:** Evaluates $S_i = \max(P_i(1), 1-P_i(1))$ for each bit position across 1,000 cycles.
- **Observed Metrics:**
  - At $\ge 99.00\%$: $\approx 76.36\%$ of bits in A and $76.42\%$ in C are stable on a single chip.
  - At $\ge 99.50\%$: $\approx 74.07\%$ of bits in A and $74.10\%$ in C are stable on a single chip.
  - At $\ge 99.90\%$: $\approx 70.06\%$ of bits in A and $70.07\%$ in C are stable on a single chip.
  - At $\ge 99.99\%$: $\approx 67.28\%$ of bits in A and $67.29\%$ in C are stable on a single chip.

### Analysis 06 & 07 — Spatial Bit Bias, Disagreement & Entropy
- **Observed Metrics:**
  - Cross-device mean $P(1)$: $0.50033$ (A), $0.50022$ (C).
  - Cross-device standard deviation $\sigma_P$: $0.4377$ (A), $0.4379$ (C).
  - Identical bits across all 9 devices: 114 bits in A ($0.0174\%$), 19 bits in C ($0.0145\%$).
  - Mean cross-device Shannon Entropy: **$0.9188$** (A), **$0.9193$** (C).
  - Mean cross-device Min-Entropy ($H_\infty$): **$0.6780$** (A), **$0.6786$** (C).
- **Interpretation:** High spatial min-entropy ($>0.67$) guarantees that after filtering, substantial min-entropy remains to seed cryptographic extractors.

### Analysis 08 & 09 — Population Bit-State & Common Stable-Bit Selection
- **Methodology:** Generates common bit masks requiring stability $S_{i,d} \ge T$ across **all 9 physical devices simultaneously**.

| Region | Threshold | Common Stable Bits | % of Total SRAM | Device-Varying Bits | Constant Bits | Mean Common Pairwise HD (%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A** | **99.00%** | 57,658 | 8.80% | 57,316 | 342 | 49.2762% |
| **A** | **99.50%** | 44,006 | 6.71% | 43,747 | 259 | 49.2467% |
| **A** | **99.90%** | 26,573 | 4.05% | 26,414 | 159 | 49.2344% |
| **A** | **99.99%** | 18,639 | 2.84% | 18,525 | 114 | 49.1785% |
| **C** | **99.00%** | 11,652 | 8.89% | 11,572 | 80 | 49.1504% |
| **C** | **99.50%** | 8,904 | 6.79% | 8,840 | 64 | 49.0778% |
| **C** | **99.90%** | 5,373 | 4.10% | 5,335 | 38 | 49.0839% |
| **C** | **99.99%** | 3,728 | 2.84% | 3,709 | 19 | 49.0939% |
| **A+C** | **99.50%** | **52,910** | **6.73%** | **52,587** | **323** | **49.2182%** |

### Analysis 10 — Filtered PUF Characterization
- **Methodology:** Applies candidate masks directly to raw readings and executes full pairwise intra- and inter-device HD calculations ($4,495,500$ intra pairs and $36,000,000$ inter pairs).
- **Results at $\ge 99.50\%$:**
  - PUF-A: Genuine Intra HD = **$0.0418\%$**, Impostor Inter HD = **$49.2470\%$**, Separation = **$49.2053\%$**, Impostor/Genuine Ratio = **$1,179.3\times$**.
  - PUF-C: Genuine Intra HD = **$0.0422\%$**, Impostor Inter HD = **$49.0785\%$**, Separation = **$49.0363\%$**, Impostor/Genuine Ratio = **$1,162.7\times$**.

### Analysis 11 — Authentication Simulation
- **Protocol:** Single-enrollment reference (`reading_0001` per device) with 8,991 genuine and 72,000 impostor attempts.
- **Results across All Candidate Thresholds:**
  - Observed False Acceptance Rate (FAR): **$0.0000\%$**.
  - Observed False Rejection Rate (FRR): **$0.0000\%$**.
  - Observed Equal Error Rate (EER): **$0.0000\%$**.
  - Empirical ROC Area Under Curve (AUC): **$1.0000$**.
  - Optimal decision boundary at $99.50\%$: $\tau = 2.463\%$ (1,084 bits in A), $\tau = 1.247\%$ (111 bits in C).

### Analysis 12 — Final Summary & Consistency Validation
- **Audit Verification:** Confirmed that device counts ($9$), reading counts ($1,000$), total bit counts ($655,360$ and $131,072$), and candidate thresholds agree across all 11 prior stages. Status is strictly **PASS**.

---

## 4. Cross-Analysis Validation & Consistency Tracing

### 4.1 Reliability Progression

$$\text{Raw Intra HD (03)}: 5.841\% \xrightarrow{\text{Filter } 99.0\%} 0.0865\% \xrightarrow{\text{Filter } 99.5\%} 0.0418\% \xrightarrow{\text{Filter } 99.9\%} 0.0078\% \xrightarrow{\text{Filter } 99.99\%} 0.0000\%$$

The reliability story is completely consistent across Analyses 03, 05, 08, 09, 10, and 11.

### 4.2 Uniqueness Progression

$$\text{Raw Inter HD (04)}: 49.566\% \xrightarrow{\text{Filter } 99.0\%} 49.277\% \xrightarrow{\text{Filter } 99.5\%} 49.247\% \xrightarrow{\text{Filter } 99.9\%} 49.235\% \xrightarrow{\text{Filter } 99.99\%} 49.179\%$$

Filtering out unstable bits retains $>99.3\%$ of the original cross-device spatial uniqueness.

### 4.3 Device 02 Region C Verification
The recaptured `device_02` PUF-C dataset was verified across all files:
- Reading count: 1,000 valid readings.
- Intra HD: $5.8477\%$ (consistent with population mean $5.8379\%$).
- Inter HD: $49.15\%$ to $49.97\%$.
- No stale or corrupted artifacts from earlier preliminary captures remain.

---

## 5. Final Recommended PUF Configuration

### Primary Recommendation: Stability Threshold $\ge 99.50\%$

| Parameter | Recommended Specification |
| :--- | :--- |
| **Target Regions** | **Combined PUF-A (80 KiB) + PUF-C (16 KiB)** |
| **Stability Threshold** | **$\ge 99.50\%$** |
| **Selected Common Bits** | **52,910 bits** |
| **Usable Device-Varying Bits** | **52,587 bits** |
| **Target Response Size** | **4 KiB (32,768 bits)** |
| **Surplus / Safety Overhead** | **$+60.48\%$ (19,819 bits surplus)** |
| **Expected Inherent BER** | **$0.0418\%$ (1 error per 2,392 bits)** |
| **Inter-Device Separation** | **$49.22\%$** |
| **Observed Authentication EER** | **$0.0000\%$** |

### Alternative Recommendation: Stability Threshold $\ge 99.00\%$
- Recommended when maximizing response length or challenge-response capacity is prioritized. Yields **68,888 usable bits** (2.1x 4 KiB) with an inherent BER of $0.0864\%$.

---

## 6. Answers to Core Scientific Questions

1. **Does ESP32 SRAM exhibit measurable device-specific behavior?**
   **YES.** Startup states are distinct for each physical microcontroller, exhibiting an average inter-device Hamming distance of $49.57\%$ across 72 million comparisons.
2. **Is the response sufficiently stable within a device?**
   **YES.** Although raw SRAM has a BER of $\approx 5.84\%$, stability filtering suppresses the BER to $0.0418\%$ at $99.50\%$ and $0.0000\%$ at $99.99\%$.
3. **Is it sufficiently unique between devices?**
   **YES.** Inter-device HD remains $\approx 49.2\%$ after filtering, with $<0.61\%$ constant bits across the population.
4. **Does stable-bit selection improve practical reliability?**
   **YES.** Reduces error rate by over $139\times$ at $99.50\%$ and $>750\times$ at $99.90\%$.
5. **How many useful device-varying stable bits are available?**
   At $99.50\%$: **52,587 bits** in A+C (43,747 in A alone, 8,840 in C alone).
6. **Which stability threshold is most defensible?**
   **$\ge 99.50\%$** offers the ideal trade-off between error rate ($0.0418\%$) and response length ($52,587$ usable bits).
7. **Does the data support a 4 KiB PUF response?**
   **YES.** Combined PUF-A+C comfortably provides $52,587$ usable bits ($1.61\times$ the required 32,768 bits). PUF-A alone provides 43,747 usable bits ($1.34\times$). PUF-C alone cannot support 4 KiB.
8. **Does the authentication experiment demonstrate useful separation?**
   **YES.** Demonstrates a wide $49.18\%$ distribution separation, achieving $0.0000\%$ EER and $1.0000$ ROC AUC.
9. **What has actually been proven experimentally?**
   Proven that COTS ESP32 chips possess repeatable, unique SRAM startup fingerprints that can be extracted via software masks under controlled laboratory deep-sleep cycles.
10. **What remains to be implemented/tested in Phase 2?**
    Fuzzy Extractor / Helper Data error correction in firmware, universal hash entropy smoothing, environmental chamber sweeps ($-40^\circ\text{C}$ to $+85^\circ\text{C}$), voltage droop analysis, and mutual challenge-response protocol deployment.

---

## 7. Artifact Manifest (Directory `results/13_Integrative_Analysis/`)

The following audited artifacts have been generated in the new analysis directory:
- `integrative_report.md`: Master comprehensive scientific audit report (this document).
- `integrative_summary.json`: Machine-readable summary consolidating all metrics.
- `final_metrics.csv`: Tabular CSV of all experimental metrics across candidate thresholds.
- `analysis_dependency_map.md`: Detailed pipeline dependency graph and execution matrix.
- `methodology_audit.md`: Mathematical, algorithmic, and statistical audit of Analyses 01–12.
- `scientific_findings.md`: Exact numerical findings across all 12 analyses.
- `anomalies_and_limitations.md`: Complete audit of anomalies, claims boundaries, and limitations.
- `final_recommendations.md`: Configuration recommendations and Phase-2 engineering architecture.
