# ESP32 SRAM-PUF Comprehensive Scientific Findings

## 1. Dataset Architecture & Integrity (Analysis 01)

| Parameter | PUF-A | PUF-C | Combined (A + C) |
| :--- | :--- | :--- | :--- |
| **Physical Address Range** | `0x3FFC71F8` – `0x3FFDB1F8` | `0x3FFB9A20` – `0x3FFBDA20` | Non-contiguous SRAM blocks |
| **Binary Size per Reading** | 81,920 bytes (80 KiB) | 16,384 bytes (16 KiB) | 98,304 bytes (96 KiB) |
| **Bit Length per Reading** | 655,360 bits | 131,072 bits | 786,432 bits |
| **Number of Devices Tested** | 9 (`device_01` to `device_09`) | 9 (`device_01` to `device_09`) | 9 devices |
| **Readings per Device** | 1,000 deep-sleep cycles | 1,000 deep-sleep cycles | 1,000 deep-sleep cycles |
| **Total Binary Files** | 9,000 files | 9,000 files | 18,000 files |
| **Total Bits Captured** | 5,898,240,000 bits | 1,179,648,000 bits | 7,077,888,000 bits |
| **Corrupted / Missing Files** | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) |
| **Integrity Validation Status**| **PASS (100% Valid)** | **PASS (100% Valid)** | **PASS (100% Valid)** |

---

## 2. Raw Response Statistics & Uniformity (Analysis 02)

| Metric | PUF-A (80 KiB) | PUF-C (16 KiB) | Interpretation |
| :--- | :--- | :--- | :--- |
| **Overall $P(\text{bit}=1)$ Across Population** | 50.0330% ($0.500330 \pm 0.00078$) | 50.0216% ($0.500216 \pm 0.00133$) | Near-perfect macroscopic 50/50 balance |
| **Overall $P(\text{bit}=0)$ Across Population** | 49.9670% | 49.9784% | No global bit skew towards 0 or 1 |
| **Mean Always-Zero Bits / Device** | 220,435 bits (33.635%) | 44,107 bits (33.651%) | Consistent static 0-bias portion |
| **Mean Always-One Bits / Device** | 220,859 bits (33.699%) | 44,204 bits (33.725%) | Consistent static 1-bias portion |
| **Mean Variable (Noisy) Bits / Device**| 214,066 bits (32.665%) | 42,761 bits (32.624%) | ~1/3 of bits exhibit temporal noise |
| **Range of Variable Bit % Across Devices**| 31.86% (`dev_07`) – 33.74% (`dev_06`) | 31.85% (`dev_07`) – 33.62% (`dev_06`) | Device 06 has highest noise, Device 07 lowest |

---

## 3. Raw Intra-Device Hamming Distance / Reliability (Analysis 03)

Exhaustive evaluation of $\binom{1000}{2} = 499,500$ pairwise distances per device ($4,495,500$ comparisons per region):

| Device | PUF-A Mean HD (bits) | PUF-A Mean HD (%) | PUF-A Std HD (bits) | PUF-C Mean HD (bits) | PUF-C Mean HD (%) | PUF-C Std HD (bits) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `device_01` | 38,444.84 | 5.8662% | 515.07 | 7,571.93 | 5.7769% | 123.04 |
| `device_02` | 38,023.65 | 5.8019% | 682.94 | 7,664.71 | 5.8477% | 146.62 |
| `device_03` | 37,482.08 | 5.7193% | 591.64 | 7,585.40 | 5.7872% | 133.90 |
| `device_04` | 38,450.88 | 5.8671% | 1,677.02 | 7,688.75 | 5.8661% | 250.23 |
| `device_05` | 38,193.83 | 5.8279% | 409.52 | 7,630.87 | 5.8219% | 104.15 |
| `device_06` | 39,547.25 | 6.0344% | 725.91 | 7,953.48 | 6.0680% | 147.56 |
| `device_07` | 37,290.48 | 5.6901% | 480.51 | 7,490.72 | 5.7150% | 123.17 |
| `device_08` | 38,606.95 | 5.8910% | 515.49 | 7,647.74 | 5.8348% | 118.66 |
| `device_09` | 38,476.82 | 5.8711% | 546.12 | 7,633.10 | 5.8236% | 125.85 |
| **Population Mean** | **38,279.64** | **5.8410%** | **682.69** | **7,651.86** | **5.8379%** | **141.46** |

**Key Takeaways:**
- Unfiltered Bit Error Rate (BER) is $5.841\%$ in PUF-A and $5.838\%$ in PUF-C.
- Device 04 exhibits higher temporal variance ($\sigma = 1,677$ bits vs. ~500 bits in other devices).
- Device 06 exhibits the highest average intra-chip error ($6.034\%$).
- Device 07 exhibits the lowest average intra-chip error ($5.690\%$).

---

## 4. Raw Inter-Device Hamming Distance / Uniqueness (Analysis 04)

Exhaustive cross-device evaluation: 36 unique pairs $\times 1,000,000 = 36,000,000$ comparisons per region ($72,000,000$ total):

| Region | Mean Inter HD (%) | Median Inter HD (%) | Std Dev Inter HD (%) | Min Pair Mean HD (%) | Max Pair Mean HD (%) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PUF-A** | **49.5660%** (324,835 bits) | 49.5232% | 0.3984% | 48.6403% (`dev_02` vs `dev_03`) | 50.2174% (`dev_07` vs `dev_08`) |
| **PUF-C** | **49.5955%** (65,006 bits) | 49.5842% | 0.3306% | 49.0017% (`dev_03` vs `dev_05`) | 50.2498% (`dev_08` vs `dev_09`) |

**Uniqueness Assessment:**
- Inter-device HD is tightly centered near $49.57\% - 49.60\%$, closely approaching the ideal $50.00\%$.
- The small negative offset ($\approx -0.43\%$) is attributable to a tiny fraction of SRAM cells having matched manufacturing bias across chips.
- Unfiltered separation between worst-case intra HD ($6.03\%$) and worst-case inter HD ($48.64\%$) is $\ge 42.61\%$, proving strong native uniqueness even before filtering.

---

## 5. Single-Device Bit Stability Distributions (Analysis 05)

Percentage of bits retaining stability $S_i \ge T$ within an individual chip:

| Stability Threshold ($T$) | PUF-A Mean Retained Bits | PUF-A Mean Retained % | PUF-C Mean Retained Bits | PUF-C Mean Retained % |
| :--- | :--- | :--- | :--- | :--- |
| **$\ge 99.00\%$** | 500,430 bits | 76.359% | 100,166 bits | 76.421% |
| **$\ge 99.50\%$** | 485,394 bits | 74.065% | 97,118 bits | 74.095% |
| **$\ge 99.90\%$** | 459,159 bits | 70.062% | 91,841 bits | 70.069% |
| **$\ge 99.99\%$** | 440,937 bits | 67.282% | 88,198 bits | 67.290% |

---

## 6. Spatial Bit Bias, Disagreement & Entropy (Analyses 06 & 07)

| Metric | PUF-A (80 KiB) | PUF-C (16 KiB) | Theoretical Ideal |
| :--- | :--- | :--- | :--- |
| **Mean Cross-Device $P(1)$** | 0.500330 | 0.500216 | 0.500000 |
| **Mean Cross-Device Std Dev $\sigma_P$** | 0.437668 | 0.437865 | 0.500000 |
| **Identical Bits Across All 9 Devices** | 114 bits (0.0174%) | 19 bits (0.0145%) | 0 bits |
| **Mean Cross-Device Shannon Entropy** | 0.918849 | 0.919276 | 1.000000 |
| **Mean Cross-Device Min-Entropy ($H_\infty$)** | 0.678035 | 0.678643 | 1.000000 |
| **Bits with Shannon Entropy $\ge 0.95$** | 358,027 bits (54.63%) | 71,845 bits (54.81%) | 100% |
| **Bits with Min-Entropy $\ge 0.90$** | 87,611 bits (13.37%) | 17,434 bits (13.30%) | 100% |

---

## 7. Population Bit-State Classification (Analysis 08)

Classification of physical bit positions across all 9 chips at threshold $T$:

| Category | PUF-A (99.00%) | PUF-A (99.50%) | PUF-A (99.90%) | PUF-A (99.99%) | PUF-C (99.00%) | PUF-C (99.50%) | PUF-C (99.90%) | PUF-C (99.99%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Stable in All 9 Chips** | 57,658 | 44,006 | 26,573 | 18,639 | 11,652 | 8,904 | 5,373 | 3,728 |
| **All 9 Stable & Same Value (Constant)** | 342 | 259 | 159 | 114 | 80 | 64 | 38 | 19 |
| **All 9 Stable with Device Variation** | **57,316** | **43,747** | **26,414** | **18,525** | **11,572** | **8,840** | **5,335** | **3,709** |
| **Stable in $\ge 8$ Chips** | 219,231 | 182,802 | 129,758 | 100,013 | 43,772 | 36,542 | 25,893 | 20,153 |
| **Stable in $\ge 7$ Chips** | 418,342 | 376,377 | 304,363 | 257,457 | 83,676 | 75,261 | 60,853 | 51,763 |

---

## 8. Common Stable-Bit Selection (Analysis 09)

Properties of the intersection mask across all 9 devices:

| Region | Threshold | Common Stable Bits | % of Total SRAM | Device-Varying Bits | Constant Bits | Mean Pairwise HD (%) | Mean Candidate Stability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A** | **99.00%** | 57,658 | 8.798% | 57,316 | 342 | 49.2762% | 0.999564 |
| **A** | **99.50%** | 44,006 | 6.715% | 43,747 | 259 | 49.2467% | 0.999791 |
| **A** | **99.90%** | 26,573 | 4.055% | 26,414 | 159 | 49.2344% | 0.999961 |
| **A** | **99.99%** | 18,639 | 2.844% | 18,525 | 114 | 49.1785% | 1.000000 |
| **C** | **99.00%** | 11,652 | 8.890% | 11,572 | 80 | 49.1504% | 0.999564 |
| **C** | **99.50%** | 8,904 | 6.793% | 8,840 | 64 | 49.0778% | 0.999791 |
| **C** | **99.90%** | 5,373 | 4.099% | 5,335 | 38 | 49.0839% | 0.999962 |
| **C** | **99.99%** | 3,728 | 2.844% | 3,709 | 19 | 49.0939% | 1.000000 |
| **A+C** | **99.00%** | **69,310** | **8.813%** | **68,888** | **422** | **49.2550%** | **0.999564** |
| **A+C** | **99.50%** | **52,910** | **6.728%** | **52,587** | **323** | **49.2182%** | **0.999791** |
| **A+C** | **99.90%** | **31,946** | **4.062%** | **31,749** | **197** | **49.2091%** | **0.999961** |
| **A+C** | **99.99%** | **22,367** | **2.844%** | **22,234** | **133** | **49.1644%** | **1.000000** |

---

## 9. Filtered PUF Response Performance (Analysis 10)

Exhaustive raw comparison on filtered bits ($4,495,500$ intra pairs, $36,000,000$ inter pairs per region):

| Region | Threshold | Selected Bits | Genuine Mean HD (%) | Impostor Mean HD (%) | Distribution Separation (%) | Impostor / Genuine Ratio |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A** | **99.00%** | 57,658 | 0.0865% | 49.2766% | 49.1901% | 569.6x |
| **A** | **99.50%** | 44,006 | 0.0418% | 49.2470% | 49.2053% | 1,179.3x |
| **A** | **99.90%** | 26,573 | 0.0078% | 49.2345% | 49.2267% | 6,325.1x |
| **A** | **99.99%** | 18,639 | 0.0000% | 49.1785% | 49.1785% | $\infty$ (0 error) |
| **C** | **99.00%** | 11,652 | 0.0860% | 49.1512% | 49.0652% | 571.4x |
| **C** | **99.50%** | 8,904 | 0.0422% | 49.0785% | 49.0363% | 1,162.7x |
| **C** | **99.90%** | 5,373 | 0.0080% | 49.0840% | 49.0760% | 6,136.4x |
| **C** | **99.99%** | 3,728 | 0.0000% | 49.0939% | 49.0939% | $\infty$ (0 error) |

---

## 10. Authentication Simulation Performance (Analysis 11)

Single-enrollment model (`reading_0001` template): 8,991 genuine comparisons, 72,000 impostor comparisons:

| Region | Threshold | Selected Bits | Genuine Mean HD (%) | Impostor Mean HD (%) | Optimal Decision Threshold ($\tau$) | Observed FAR | Observed FRR | Observed EER | ROC AUC |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A** | **99.00%** | 57,658 | 0.1149% | 49.2780% | 2.9484% (1,700 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **A** | **99.50%** | 44,006 | 0.0596% | 49.2468% | 2.4633% (1,084 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **A** | **99.90%** | 26,573 | 0.0102% | 49.2352% | 1.6295% (433 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **A** | **99.99%** | 18,639 | 0.0000% | 49.1785% | 0.0000% (0 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **C** | **99.00%** | 11,652 | 0.1104% | 49.1527% | 1.4075% (164 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **C** | **99.50%** | 8,904 | 0.0708% | 49.0819% | 1.2466% (111 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **C** | **99.90%** | 5,373 | 0.0164% | 49.0840% | 0.5956% (32 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |
| **C** | **99.99%** | 3,728 | 0.0000% | 49.0939% | 0.0000% (0 bits) | 0.0000% | 0.0000% | **0.0000%** | **1.0000** |

---

## 11. Final Summary & Integrity Verification (Analysis 12)

- Analysis 12 confirmed that all 12 required result files exist, all device counts agree ($9$), all reading counts agree ($1,000$), all bit counts agree ($655,360$ and $131,072$), and the threshold set $\{99.00, 99.50, 99.90, 99.99\}$ is identical across all stages.
- The dataset check status is strictly **PASS**.
