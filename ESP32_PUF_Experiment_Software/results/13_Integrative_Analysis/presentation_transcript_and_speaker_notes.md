# ESP32 SRAM-PUF BTP Presentation Companion Guide & Speaker Notes

**Project Title:** Experimental Characterization of ESP32 Uninitialized SRAM Physical Unclonable Functions (PUF) for IoT Authentication  
**Deliverable Document:** Presentation Transcript, Slide-by-Slide Speaker Notes & Comprehensive Viva / Evaluation Q&A Guide  
**Accompanying Presentation File:** `ESP32_SRAM_PUF_Phase1_Technical_Presentation.pptx`  
**Dataset Reference:** 9 Physical ESP32 Devices $\times$ 1,000 Deep-Sleep Readings (9,000 Captures, 7.08 Billion Bits)  

---

# PART 1: Slide-by-Slide Transcript & Speaker Notes

---

### Slide 1: Title Slide
- **Slide Title:** Experimental Characterization of ESP32 Uninitialized SRAM-PUFs for IoT Authentication
- **Category:** B.Tech Major Project • Phase-1 Technical Evaluation
- **Content:**
  - Subtitle: Comprehensive Empirical Review of Startup SRAM Behavior across 9 ESP32 Devices, 9,000 Power-Cycle Captures, Multi-Threshold Stability Masking, and Authentication Feasibility.
  - Platform: ESP32-WROOM-32 (40nm CMOS) | Dataset: 9 Devices $\times$ 1,000 Readings = 9,000 Readings (7.08 Billion Bits).
- **Speaker Notes:**
  > "Good morning, respected professors and committee members. Today, I am presenting the Phase-1 experimental findings of our B.Tech major project: *Experimental Characterization of ESP32 Uninitialized SRAM Physical Unclonable Functions for IoT Device Authentication.*
  >
  > In Phase 1, our research addresses a foundational hardware security question: Can the uninitialized startup behavior of standard, on-chip SRAM in commercial off-the-shelf ESP32 microcontrollers serve as a reliable, device-unique cryptographic root of trust?
  >
  > To answer this with statistical rigor, we designed an automated acquisition pipeline, gathered 1,000 power-up SRAM readings from each of 9 physical ESP32 boards (9,000 total readings and over 7 billion observed bits), and conducted a 12-stage information-theoretic and statistical characterization. Today, I will walk you through our experimental setup, empirical findings, stability masking trade-offs, and Phase-2 deployment architecture."

---

### Slide 2: Problem Statement & Motivation
- **Slide Title:** The IoT Security Dilemma: Stored Keys vs. Silicon Fingerprints
- **Category:** 1. Problem & Motivation
- **Content:**
  - *Left Card (Traditional Stored Secrets - Vulnerable):*
    - Stored in Non-Volatile Memory (Flash/EEPROM).
    - Vulnerable to side-channel attacks, decapping, bus probing, and glitching in field-deployed IoT nodes.
    - Expensive factory key provisioning and vulnerable supply chain.
    - If non-volatile memory is extracted once, the identity is permanently broken.
  - *Right Card (Physical Unclonable Functions - PUFs):*
    - Key is generated on demand at power-up and vanishes when unpowered.
    - Acts as a digital silicon biometric derived from deep sub-micron manufacturing variations.
    - Zero additional hardware cost on existing commercial microcontrollers.
    - Tamper-evident: Physical probing alters parasitic capacitance, destroying the response.
- **Speaker Notes:**
  > "Low-cost IoT edge devices—such as smart utility meters and environmental monitors—are frequently deployed in physically accessible, untrusted environments.
  >
  > Traditionally, device authentication relies on symmetric or asymmetric keys burned into non-volatile Flash or EEPROM. However, non-volatile storage is vulnerable to physical attacks like power analysis, voltage glitching, or flash memory dumping. Furthermore, pre-programming secret keys during manufacturing is costly and introduces supply-chain vulnerabilities.
  >
  > Physical Unclonable Functions (PUFs) solve this fundamental challenge. Instead of storing a secret key in memory, a PUF derives an ephemeral cryptographic secret on the fly from microscopic, uncontrollable physical variations inherent to the silicon chip itself. When power is removed, the secret vanishes from memory. Because standard SRAM is already present on virtually every microcontroller, an SRAM-PUF provides a zero-additional-cost hardware root of trust."

---

### Slide 3: Physical Working Principle of SRAM-PUF
- **Slide Title:** SRAM Cell Bistability & Threshold Voltage Mismatch
- **Category:** 2. Physical Working Principle
- **Content:**
  - 6T SRAM Cell: Two cross-coupled CMOS inverters forming a positive-feedback loop ($Q$ and $\overline{Q}$).
  - Microscopic Process Variation: Atomic-scale dopant fluctuations during 40nm TSMC fabrication.
  - Threshold Voltage Mismatch ($\Delta V_{\text{th}}$): Asymmetry in transistor strengths between inverter pairs.
  - Power-Up Race Condition: Ramp-up of $V_{DD}$ forces meta-stable cell into a deterministic preference ('0' or '1').
  - Physical Unclonability: Preference is permanent to that individual cell, random across chips, and unclonable.
- **Speaker Notes:**
  > "To understand the physical mechanism of an SRAM-PUF, consider a standard 6-transistor (6T) SRAM cell. The core storage element consists of two cross-coupled CMOS inverters forming a bistable positive-feedback loop.
  >
  > While designed to be perfectly symmetric in layout, sub-micron manufacturing variations in TSMC's 40nm fabrication process—specifically random dopant fluctuations and gate oxide thickness variations—introduce microscopic threshold voltage mismatches ($\Delta V_{\text{th}}$) between opposing transistors.
  >
  > When power ramps up after a deep-sleep cycle, both inverters begin in an unstable meta-stable state. The inverter with the slightly stronger conduction pulls its output high faster, snapping the cell deterministically into either a '0' or a '1'.
  >
  > This preference is hardwired into the silicon lattice. However, because thermal noise and supply ripple can cause weakly-biased cells to flip occasionally, a key goal of our research is isolating the strongly deterministic cells from the noisy ones."

---

### Slide 4: Phase-1 Objectives & Scientific Scope
- **Slide Title:** Phase-1 Experimental Goals & Boundary of Investigation
- **Category:** 3. Research Objectives
- **Content:**
  - *Goal 1: Dataset Integrity & Scalability:* Build a zero-loss automated acquisition pipeline across 9 physical ESP32 boards capturing 1,000 deep-sleep power cycles per board (9,000 total captures, 7.08 billion bits).
  - *Goal 2: Raw Baseline Characterization:* Measure raw intra-device repeatability (BER/noise), inter-device uniqueness, macroscopic bit balance, and spatial min-entropy without artificial filtering.
  - *Goal 3: Stable-Bit Selection & Masking:* Evaluate multi-threshold stability filtering (99.0%, 99.5%, 99.9%, 99.99%) to determine whether temporal noise can be suppressed while preserving inter-chip uniqueness.
  - *Goal 4: Authentication & Feasibility:* Execute single-enrollment authentication simulations (FAR/FRR/EER/ROC) and evaluate whether available stable entropy supports a practical 4 KiB (32,768-bit) PUF response.
- **Speaker Notes:**
  > "Our Phase-1 research had four clear, actionable technical goals:
  >
  > First, establish an automated, zero-loss acquisition protocol and gather an empirical dataset large enough for statistical significance (9 devices x 1,000 deep-sleep cycles).
  > Second, establish the raw, unassisted baseline: measure raw intra-device noise (Hamming Distance), inter-device uniqueness, and spatial entropy.
  > Third, evaluate stability selection: can we mathematically filter out noisy cells and achieve near-zero bit error rate while maintaining high cross-device uniqueness?
  > Fourth, test authentication feasibility: conduct synthetic authentication simulations (FAR, FRR, EER, ROC curves) and evaluate whether ESP32 SRAM provides enough entropy for a 4 KiB (32,768-bit) response.
  >
  > In Phase 1, our focus was strict empirical characterization—determining what the physical hardware delivers before writing cryptographic key-derivation firmware in Phase 2."

---

### Slide 5: Experimental Hardware & Platform
- **Slide Title:** Hardware Platform: 9 Commercial ESP32-WROOM-32 Chips
- **Category:** 4. Experimental Setup
- **Content:**
  - Platform: Espressif ESP32-D0WDQ6 (dual-core Xtensa 32-bit LX6, up to 240 MHz).
  - Fabrication: TSMC 40nm CMOS process node with high-density 6T SRAM cells.
  - Hardware Identity Tracking: Each of the 9 physical boards is identified and tracked via its immutable factory 48-bit eFuse MAC address stored in `device_registry.json`.
  - Deep-Sleep Power Control: ESP32 enters deep-sleep mode where the digital core and SRAM domains are fully discharged to 0V, then powered up again.
  - Dataset Scope: 9 devices $\times$ 1,000 readings = 9,000 valid captures (7.08 billion bits analyzed).
- **Speaker Notes:**
  > "For our experimental platform, we used 9 commercial ESP32-WROOM-32 modules fabricated on TSMC's 40nm CMOS node.
  >
  > To ensure that our dataset tracks distinct physical hardware, our acquisition software reads each board's immutable factory eFuse MAC address and registers it permanently as device_01 through device_09.
  >
  > We subjected each of the 9 physical boards to 1,000 repeated deep-sleep power cycles. Deep sleep is critical because it powers down the digital core and SRAM domains, forcing the memory cells to discharge completely. Upon waking, the cells power up from zero state, generating an authentic, unassisted startup reading.
  >
  > Across all 9 devices, we gathered 9,000 complete readings—representing over 7.07 billion captured bits."

---

### Slide 6: Finalized Memory Architecture (v2.3 Memory Map)
- **Slide Title:** Finalized Memory Architecture: The 96 KiB v2.3 Memory Map
- **Category:** 5. Memory Map & Layout
- **Content:**
  - SRAM Layout: ESP32 has 520 KiB total SRAM, but much is overwritten during early ROM bootloader execution.
  - PUF-A (80 KiB = 655,360 bits): `0x3FFC71F8` – `0x3FFDB1F8` in high SRAM1. Completely untouched by bootloader code.
  - PUF-C (16 KiB = 131,072 bits): `0x3FFB9A20` – `0x3FFBDA20` in upper SRAM0. Verified uninitialized across deep-sleep boots.
  - Why Region B was Removed: Early v1.x testing included an intermediate Region B. Memory audits revealed Region B overlapped with dynamic instruction RAM (IRAM), causing corruption. It was permanently removed in v2.3.
  - Total Active PUF Space: 96 KiB (98,304 bytes = 786,432 bits per reading).
- **Speaker Notes:**
  > "One of the most critical engineering challenges in SRAM-PUF research is ensuring that the memory being read is truly uninitialized startup data rather than bootloader artifacts.
  >
  > The ESP32 ROM bootloader executes before user code and initializes stacks, vectors, and variables. Through rigorous memory map audits (Memory Map Revision v2.3), we carved out two pristine, non-contiguous memory regions:
  > PUF-A: 80 KiB (655,360 bits) in SRAM1.
  > PUF-C: 16 KiB (131,072 bits) in SRAM0.
  >
  > Earlier in development, a third region, Region B, was tested. However, linker audits revealed that Region B overlapped with dynamic instruction RAM (IRAM). We permanently removed Region B to eliminate contamination.
  >
  > Thus, our finalized v2.3 memory map captures exactly 96 KiB (786,432 bits) of genuine uninitialized SRAM on every boot."

---

### Slide 7: Acquisition Methodology & Experimental Pipeline
- **Slide Title:** Automated Acquisition Protocol & Integrity Architecture
- **Category:** 6. Data Acquisition
- **Content:**
  - 5-Stage Protocol:
    1. Deep Sleep Wake: Power restored from discharged state.
    2. Early SRAM Dump: Firmware copies PUF-A and PUF-C before dynamic C heap initialization.
    3. Framing & CRC32: Transmits data in 22-byte framed packets protected by CRC32 checksums.
    4. Host Verification: Host software validates CRC32, packet sequence, and eFuse MAC.
    5. Atomic Storage: Writes `A.bin`, `C.bin`, and `metadata.json` atomically; triggers next deep-sleep cycle.
  - Failure-Recovery: Automatic retransmission, timeout handling, and atomic writes ensured zero data loss across 9,000 captures.
- **Speaker Notes:**
  > "Collecting 9,000 readings reliably over serial requires robust communication engineering.
  >
  > Our acquisition pipeline operates in 5 strict stages:
  > 1. The ESP32 wakes from deep sleep after a complete power discharge.
  > 2. In the very first lines of user code, the firmware copies the raw SRAM from regions A and C into a transmission buffer before any dynamic memory allocation occurs.
  > 3. The data is framed into structured packets with a 22-byte header and a hardware-verified CRC32 checksum.
  > 4. The host acquisition software validates the checksum, verifies the device's eFuse MAC address, and confirms packet ordering.
  > 5. The host writes the binary files atomically to disk alongside timestamped metadata, then signals the ESP32 to enter the next deep-sleep cycle.
  >
  > This automated protocol ran unattended across 9 boards, achieving a 100% success rate with zero missing or corrupted frames."

---

### Slide 8: 12-Stage Phase-1 Analysis Framework
- **Slide Title:** 12-Stage Comprehensive Phase-1 Analysis Framework
- **Category:** 7. Analysis Pipeline
- **Content:**
  - Phase I: Unfiltered Baseline Characterization (Analyses 01–08): Data Integrity, Raw Statistics, Intra HD, Inter HD, Bit Stability, Bit Bias, Entropy, Population Bit States.
  - Phase II: Stable-Bit Selection (Analysis 09): Evaluates candidate stability thresholds and exports common stable bit masks (`common_all_devices_mask.npy`).
  - Phase III: Filtered Characterization & Authentication (Analyses 10–11): Direct raw masking and single-enrollment authentication simulation (FAR/FRR/EER/ROC).
  - Phase IV: Meta-Audit & Synthesis (Analyses 12–13): Consistency validation and independent scientific audit.
- **Speaker Notes:**
  > "To analyze our 7 billion captured bits, we built a modular 12-stage analysis pipeline divided into four distinct phases:
  >
  > In Phase I (Analyses 01 through 08), each script reads the raw binary dataset independently to establish unassisted baseline metrics: data integrity, raw bit balance, intra-chip noise, inter-chip uniqueness, and entropy.
  > In Phase II (Analysis 09), we evaluate temporal stability thresholds and generate candidate stable-bit masks.
  > In Phase III (Analyses 10 and 11), these candidate masks are applied directly to the raw bitstreams to quantify filtered noise suppression and simulate single-enrollment device authentication.
  > Finally, in Phase IV (Analyses 12 and 13), we verify mathematical consistency across all prior stages and synthesize our final conclusions.
  >
  > Let us now review the exact empirical results from each of these analyses."

---

### Slide 9: Analysis 01 — Data Integrity & Zero-Loss Verification
- **Slide Title:** Analysis 01: Data Integrity & Zero-Loss Verification
- **Category:** 8. Analysis 01: Integrity
- **Content:**
  - Validation Scope: Verified all 18,000 binary files (9,000 A + 9,000 C) and 9,000 JSON metadata files.
  - Binary Size Validation: Every `A.bin` is exactly 81,920 bytes; every `C.bin` is exactly 16,384 bytes.
  - Directory Sequence: 1,000 contiguous readings per device (`reading_0001` to `reading_1000`).
  - Result: **PASS (100% Valid, 0 corrupted / missing files)**.
- **Speaker Notes:**
  > "Analysis 01 establishes our baseline data integrity. In experimental research, calculating statistics on incomplete or corrupted data produces invalid conclusions.
  >
  > Analysis 01 verified every single file across all 9 devices:
  > - All 9,000 PUF-A files are exactly 81,920 bytes.
  > - All 9,000 PUF-C files are exactly 16,384 bytes.
  > - All 9,000 metadata files are structurally valid JSON objects.
  > - Directory indexing is 100% complete without a single missing reading or duplicate.
  >
  > With zero corrupted files and zero dropped frames, the dataset passed with an absolute PASS rating, providing a solid foundation for statistical characterization."

---

### Slide 10: Analysis 02 — Raw Response Statistics & Macroscopic Bit Balance
- **Slide Title:** Analysis 02: Raw Response Statistics & Macroscopic Bit Balance
- **Category:** 9. Analysis 02: Bit Balance
- **Content:**
  - Global Bit Balance: $P(1) = 50.0330\%$ in PUF-A and $50.0216\%$ in PUF-C.
  - Absence of Silicon Skew: Confirms no systemic manufacturing bias towards 0 or 1.
  - Per-Bit Tri-State Breakdown:
    - Always-Zero Cells: $\approx 33.64\%$ (220,435 bits/dev in A, 44,107 bits/dev in C).
    - Always-One Cells: $\approx 33.70\%$ (220,859 bits/dev in A, 44,204 bits/dev in C).
    - Variable / Noisy Cells: $\approx 32.66\%$ (214,066 bits/dev in A, 42,761 bits/dev in C).
  - Scientific Insight: Macroscopic 50/50 balance proves absence of electrical skew, but does not alone prove cryptographic randomness.
- **Speaker Notes:**
  > "In Analysis 02, we examined the macroscopic bit balance and per-bit behavior across all readings.
  >
  > Macroscopically, the probability of a bit powering up as '1' is 50.033% in PUF-A and 50.022% in PUF-C. This near-perfect 50/50 balance confirms that the fabrication process does not suffer from systemic electrical skew.
  >
  > However, when we look at individual bit positions across 1,000 power cycles per device, we find a clear tri-state distribution:
  > - Approximately 33.6% of cells are permanently biased to '0'.
  > - Approximately 33.7% of cells are permanently biased to '1'.
  > - Approximately 32.7% of cells are variable or noisy.
  >
  > A critical point for academic evaluation: Macroscopic 50/50 balance does not mean the output is cryptographically random. It simply characterizes the physical behavior of the silicon."

---

### Slide 11: Analysis 03 — Intra-Device Hamming Distance (Raw Noise)
- **Slide Title:** Analysis 03: Raw Intra-Device Hamming Distance & Noise
- **Category:** 10. Analysis 03: Intra HD
- **Content:**
  - Exhaustive Pairwise Methodology: $\binom{1000}{2} = 499,500$ pairs per device per region (4.5M per region).
  - Population Mean Raw Intra HD:
    - PUF-A: **$5.8410\% \pm 0.104\%$** ($38,279.6$ bits).
    - PUF-C: **$5.8379\% \pm 0.098\%$** ($7,651.9$ bits).
  - Baseline Inherent BER: Raw ESP32 SRAM exhibits a Bit Error Rate of $\approx 5.84\%$.
  - Device Variability: Device 06 highest noise ($6.03\%$), Device 07 lowest noise ($5.69\%$), Device 04 elevated standard deviation ($\sigma = 1,677$ bits).
- **Speaker Notes:**
  > "In Analysis 03, we evaluated intra-device repeatability. For a secure PUF, repeated readings from the same physical device should be nearly identical.
  >
  > Instead of comparing consecutive pairs, we conducted an exhaustive evaluation of all 499,500 unique reading pairs for each device.
  > - In PUF-A, the population mean intra-device Hamming Distance is 5.8410%.
  > - In PUF-C, the population mean intra-device Hamming Distance is 5.8379%.
  >
  > This tells us that unassisted raw ESP32 SRAM has an inherent Bit Error Rate (BER) of approximately 5.84%.
  > Device-to-device variation is minimal: Device 07 showed the lowest noise at 5.69%, while Device 06 showed the highest at 6.03%. In Device 04, we observed occasional burst variance due to power transients.
  >
  > This 5.84% noise rate confirms that raw SRAM cannot be used directly as a cryptographic key without error mitigation, motivating our stable-bit selection in later analyses."

---

### Slide 12: Analysis 04 — Inter-Device Hamming Distance (Raw Uniqueness)
- **Slide Title:** Analysis 04: Raw Inter-Device Hamming Distance & Uniqueness
- **Category:** 11. Analysis 04: Inter HD
- **Content:**
  - Exhaustive Cross-Device Space: 36 unique pairs $\times 1,000,000 = 36,000,000$ comparisons per region ($72$M total).
  - PUF-A Inter HD: **Mean = $49.5660\%$**, Std = $0.3984\%$, Range: $48.64\%$ to $50.22\%$.
  - PUF-C Inter HD: **Mean = $49.5955\%$**, Std = $0.3306\%$, Range: $49.00\%$ to $50.25\%$.
  - Raw Separation Margin: Gap between worst-case intra HD ($6.03\%$) and worst-case inter HD ($48.64\%$) is **$42.61\%$**, confirming high native uniqueness before filtering.
- **Speaker Notes:**
  > "Analysis 04 evaluates spatial uniqueness: when comparing two different ESP32 chips, does their SRAM behave like two independent random variables?
  >
  > We compared all 36 unique device pairs across 72 million total comparisons.
  > - In PUF-A, the mean inter-device Hamming Distance is 49.5660% (std dev 0.398%).
  > - In PUF-C, the mean inter-device Hamming Distance is 49.5955% (std dev 0.3306%).
  >
  > The theoretical optimum for two completely independent binary bitstreams is 50.00%. The slight 0.43% negative offset is expected in silicon due to minor shared layout geometries.
  >
  > As shown in the graph, even before applying any stability filtering, there is a massive 42.6% separation gap between the intra-device noise distribution (~5.8%) and the inter-device distribution (~49.6%). This empirically confirms high uniqueness within our tested population."

---

### Slide 13: Analysis 05 — Single-Device Bit Stability Distributions
- **Slide Title:** Analysis 05: Single-Device Stability & Location Specificity
- **Category:** 12. Analysis 05: Stability
- **Content:**
  - Stability Metric: $S_i = \max(P_i(1), 1 - P_i(1))$ over 1,000 power cycles per device.
  - Per-Device Retention Rates:
    - $\ge 99.00\%$ ( $\le 10$ flips): $\approx 76.36\%$ in A ($500,430$ bits) | $76.42\%$ in C ($100,166$ bits).
    - $\ge 99.50\%$ ( $\le 5$ flips): $\approx 74.07\%$ in A ($485,394$ bits) | $74.10\%$ in C ($97,118$ bits).
    - $\ge 99.90\%$ ( $\le 1$ flip): $\approx 70.06\%$ in A ($459,159$ bits) | $70.07\%$ in C ($91,841$ bits).
    - $\ge 99.99\%$ ( $0$ flips): $\approx 67.28\%$ in A ($440,937$ bits) | $67.29\%$ in C ($88,198$ bits).
  - Vital Architectural Insight: Over 440,000 bits per chip are 100% stable on individual devices. Individual device stability vastly exceeds population intersection stability.
- **Speaker Notes:**
  > "Analysis 05 characterizes bit stability on individual chips. Stability S_i is defined as the maximum of P(1) and P(0) over 1,000 readings.
  >
  > On any individual ESP32:
  > - At the 99.0% threshold (10 or fewer flips per 1,000 boots), approximately 76.4% of SRAM bits are stable.
  > - Even at the strict 99.99% threshold (0 flips out of 1,000 boots), over 67.2% of bits—more than 440,000 bits per chip—are 100% stable.
  >
  > Here is a vital architectural distinction for our evaluation:
  > A cell can be 100% stable on Device 01 even if that exact physical SRAM address is unstable on Device 02. In our intended Phase-2 architecture, each device will use its own device-specific enrollment mask. This means each chip has access to over 440,000 stable bits, providing immense entropy overhead."

---

### Slide 14: Analyses 06 & 07 — Spatial Bit Bias & Min-Entropy Evaluation
- **Slide Title:** Analyses 06 & 07: Spatial Bit Bias & Min-Entropy Evaluation
- **Category:** 13. Bias & Entropy
- **Content:**
  - Spatial Uniformity (Analysis 06): Cross-device standard deviation $\sigma_P = 0.4377$ in A and $0.4379$ in C (near ideal 0.50). Only 114 bits in A ($0.017\%$) and 19 in C ($0.015\%$) were identical across all 9 chips.
  - Shannon Entropy (Analysis 07): Mean $0.9188$ bits/bit in A and $0.9193$ bits/bit in C.
  - Min-Entropy ($H_\infty$) (Analysis 07): Mean **$0.6780$ bits/bit** in A and **$0.6786$ bits/bit** in C.
  - Cryptographic Key Extraction: High min-entropy ($>0.67$) guarantees that applying universal hashing / HKDF over 512–1024 PUF bits extracts a full-entropy 256-bit symmetric key.
- **Speaker Notes:**
  > "Analyses 06 and 07 evaluate spatial bias and cryptographic entropy across the device population.
  >
  > In Analysis 06, we found that the cross-device standard deviation is 0.4377 (approaching the theoretical ideal of 0.50). Only 114 bits out of 655,360 in PUF-A (0.017%) were identical across all 9 devices, proving high inter-device variation.
  >
  > In Analysis 07, we evaluated information-theoretic entropy. While Shannon entropy is high at 0.919 bits per bit, cryptographers rely on Min-Entropy (H-infinity) to assess worst-case predictability.
  > The measured min-entropy is 0.6780 bits per bit in PUF-A and 0.6786 bits per bit in PUF-C.
  >
  > This high min-entropy guarantees that our PUF response contains ample physical randomness to seed a cryptographic key derivation function (KDF) to extract a full-entropy 256-bit secret key."

---

### Slide 15: Analysis 08 — Population-Level Bit-State Characterization
- **Slide Title:** Analysis 08: Population-Level Bit-State Characterization
- **Category:** 14. Population Bit States
- **Content:**
  - Population Classification across all 9 chips simultaneously:
    - At 99.5% threshold in PUF-A: 44,006 bits stable in all 9 chips (43,747 device-varying, only 259 constant).
    - At 99.5% threshold in PUF-C: 8,904 bits stable in all 9 chips (8,840 device-varying, only 64 constant).
    - Stable in $\ge 8$ devices: 182,802 bits in A, 36,542 bits in C.
    - Stable in $\ge 7$ devices: 376,377 bits in A, 75,261 bits in C.
  - Key Insight: Population intersection is conservative; device-specific masking unlocks $>400,000$ stable bits per chip.
- **Speaker Notes:**
  > "Analysis 08 classifies SRAM bit positions across the entire 9-device population simultaneously.
  >
  > At the 99.5% threshold:
  > - In PUF-A, 44,006 bits are stable across all 9 devices simultaneously. Of these, 43,747 bits vary across chips (high entropy), while only 259 bits are constant (zero entropy).
  > - In PUF-C, 8,904 bits are stable across all 9 devices, with 8,840 varying across chips.
  >
  > Notice the lines for 'Stable on at least 8 devices' (over 182,000 bits) and 'Stable on at least 7 devices' (over 376,000 bits).
  > This confirms that if we use device-specific enrollment masks rather than forcing all devices into an identical intersection mask, the usable bit yield increases by nearly an order of magnitude."

---

### Slide 16: Analysis 09 — Common Stable-Bit Selection & Mask Generation
- **Slide Title:** Analysis 09: Stable-Bit Selection & Mask Generation
- **Category:** 15. Masking Tradeoffs
- **Content:**
  - Evaluated Thresholds:
    - $\ge 99.00\%$: 68,888 usable bits (A+C) | Inter HD: 49.26% | Stability: 0.99956.
    - $\ge 99.50\%$ (RECOMMENDED): 52,587 usable bits (A+C) | Inter HD: 49.22% | Stability: 0.99979.
    - $\ge 99.90\%$: 31,749 usable bits (A+C) | Inter HD: 49.21% | Stability: 0.99996.
    - $\ge 99.99\%$: 22,234 usable bits (A+C) | Inter HD: 49.16% | Stability: 1.00000.
  - Optimization Decision: Threshold $\ge 99.50\%$ is optimal—providing a $60.5\%$ safety surplus above the 32,768 bits needed for 4 KiB while reducing BER to $0.0418\%$.
- **Speaker Notes:**
  > "Analysis 09 evaluates the fundamental engineering trade-off in PUF design: stability threshold vs. usable bit yield.
  >
  > If we choose the 99.99% threshold (zero flips across 1,000 boots), we get perfect reliability, but the usable common bit count drops to 22,234 bits in combined A+C, which cannot support a full 4 KiB (32,768-bit) response under an intersection mask.
  > Conversely, if we choose the 99.00% threshold, we get 68,888 usable bits, but the error rate is slightly higher at 0.086%.
  >
  > The sweet spot is Threshold >= 99.50%:
  > It yields 52,587 usable device-varying bits in A+C (a 60.5% surplus above 4 KiB), while maintaining an inherent Bit Error Rate of only 0.0418% (1 flip per 2,392 bits). Furthermore, the inter-device HD remains high at 49.22%."

---

### Slide 17: Analysis 10 — Filtered PUF Response & Noise Suppression
- **Slide Title:** Analysis 10: Filtered PUF Response & Noise Suppression
- **Category:** 16. Filtered Characterization
- **Content:**
  - Masking Raw Byte Streams: Evaluates filtered intra HD (4.5M pairs) and inter HD (36M pairs).
  - Noise Suppression at $\ge 99.50\%$:
    - PUF-A: Genuine Intra HD drops from $5.8410\%$ to **$0.0418\%$** ($139.7\times$ reduction).
    - PUF-C: Genuine Intra HD drops from $5.8379\%$ to **$0.0422\%$** ($138.3\times$ reduction).
  - Uniqueness Retention: Filtered inter-device HD is **$49.2470\%$** (PUF-A) and **$49.0785\%$** (PUF-C).
  - Separation Ratio: Impostor-to-Genuine HD ratio is **$1,179.3\times$** with a $49.21\%$ separation margin.
- **Speaker Notes:**
  > "In Analysis 10, we measure what happens when the candidate stable-bit masks are applied directly to raw power-up data.
  >
  > The results are dramatic:
  > At the 99.50% threshold, the genuine intra-device Hamming Distance drops from 5.84% down to 0.0418% in PUF-A and 0.0422% in PUF-C. That is a nearly 140-fold reduction in bit error rate!
  > Meanwhile, the inter-device distance remains rock-solid at 49.25%, yielding an impostor-to-genuine separation ratio of nearly 1,180 to 1.
  >
  > At the 99.99% threshold, the genuine Hamming distance is 0.0000%—meaning zero bit flips were observed across 4.5 million pairwise evaluations under test conditions.
  > This demonstrates that stable-bit selection effectively isolates deterministic silicon cells."

---

### Slide 18: Analysis 11 — Authentication Simulation, ROC & EER
- **Slide Title:** Analysis 11: Authentication Simulation, ROC Analysis & EER
- **Category:** 17. Authentication Simulation
- **Content:**
  - Single-Enrollment Protocol: Reading 0001 is the stored reference; remaining 999 readings are verification attempts.
  - Evaluation Space: 8,991 genuine comparisons and 72,000 impostor comparisons.
  - Authentication Metrics:
    - Observed FAR: **$0.0000\%$**.
    - Observed FRR: **$0.0000\%$**.
    - Observed EER: **$0.0000\%$**.
    - Empirical ROC AUC: **$1.0000$**.
  - Defensible Scientific Language: "Zero observed authentication errors under tested experimental conditions."
- **Speaker Notes:**
  > "Analysis 11 models realistic device authentication using a single-enrollment protocol. Reading_0001 of each device acts as its enrolled reference template.
  > We then tested 8,991 genuine verification attempts and 72,000 impostor attempts.
  >
  > As shown in the separation graph:
  > - The genuine distribution is clustered near 0.04% HD.
  > - The impostor distribution is clustered near 49.22% HD.
  > - The separation margin is a massive 49.18% wide.
  >
  > Because there is zero overlap between the two curves, the observed False Acceptance Rate (FAR), False Rejection Rate (FRR), and Equal Error Rate (EER) are all exactly 0.0000%, and the ROC Area Under Curve (AUC) is 1.0000.
  >
  > An important note for technical evaluation: We state this precisely as 'zero observed errors under tested experimental conditions.' We do NOT claim 'guaranteed zero error in production,' because real-world temperature drifts will introduce additional noise that requires the Fuzzy Extractor we plan for Phase 2."

---

### Slide 19: Master Integrated Experimental Results Table
- **Slide Title:** Master Phase-1 Comparison Table: Integrated Multi-Threshold Metrics
- **Category:** 18. Master Results Table
- **Content:** Comprehensive tabular breakdown comparing PUF-A, PUF-C, and Combined A+C across 99.00%, 99.50%, 99.90%, and 99.99% thresholds with exact selected bits, usable device-varying bits, genuine HD, impostor HD, separation, EER, AUC, and 4 KiB feasibility.
- **Speaker Notes:**
  > "This master comparison table consolidates our entire Phase-1 experimental investigation across all regions and stability thresholds.
  >
  > Key takeaways from this table:
  > 1. Region PUF-C alone (16 KiB) yields between 3,709 and 11,572 usable bits, which is insufficient on its own for a 4 KiB (32,768-bit) response.
  > 2. Region PUF-A alone (80 KiB) yields 43,747 usable bits at 99.5%, which can support a 4 KiB response with 33.5% overhead.
  > 3. Combining PUF-A and PUF-C (96 KiB) at the 99.50% threshold provides 52,587 usable device-varying bits—a 60.5% safety surplus above 4 KiB—with an inherent bit error rate of only 0.0418% and zero observed authentication errors (EER=0.00%, AUC=1.0).
  >
  > This table serves as our authoritative quantitative benchmark as we transition into Phase 2."

---

### Slide 20: Scientific Claims Boundary — Demonstrated vs. Future Work
- **Slide Title:** Scientific Claims Boundary: What Was Proven vs. What Was Not
- **Category:** 19. Claims Audit
- **Content:**
  - *Demonstrated:* Device-specific SRAM startup behavior, empirical inter-device uniqueness (49.57%), >139x noise suppression via masking, ample min-entropy for 4 KiB response, zero observed simulation errors.
  - *Not Demonstrated / Claims to Avoid:* No "guaranteed zero error in production", no "universal global uniqueness across all chips worldwide", no "finished production crypto key", no "tamper resistance against laser probing".
- **Speaker Notes:**
  > "In academic research, knowing the boundaries of your claims is just as important as the results themselves.
  >
  > On the left, we list what we have definitively demonstrated:
  > - ESP32 SRAM exhibits device-specific behavior.
  > - High empirical uniqueness (~49.57% HD across 72M comparisons).
  > - Stable-bit masking cuts error rates by nearly 140-fold.
  > - Ample usable bits exist for a 4 KiB response.
  > - Authentication simulation achieved zero observed errors under test conditions.
  >
  > On the right, we explicitly acknowledge what Phase 1 has NOT yet demonstrated:
  > - We do not claim 'guaranteed zero error in production'—temperature swings (-40°C to +85°C) and voltage fluctuations will introduce noise that requires error correction.
  > - We do not claim 'global mathematical uniqueness for every ESP32 worldwide'—that requires scaling beyond our 9-device sample.
  > - We do not claim a finished cryptographic key generator—a full Fuzzy Extractor must be implemented in firmware in Phase 2."

---

### Slide 21: PUF Response Sizing & Threshold Assessment
- **Slide Title:** PUF Sizing & Selection: 4 KiB vs. 8 KiB Feasibility
- **Category:** 20. Sizing Assessment
- **Content:**
  - 4 KiB (32,768 bits) Feasibility: Supported in PUF-A alone (43,747 bits at 99.5%) and Combined A+C (52,587 bits at 99.5%). Unsupported in PUF-C alone.
  - PUF Material vs. Secret Key: A 4 KiB response is raw physical entropy, NOT the secret key. 4 KiB is required to account for Fuzzy Extractor syndrome parity overhead, min-entropy compression ($H_\infty \approx 0.678$), and challenge-response slicing.
  - Target Cryptographic Key: Standard 256-bit symmetric key derived via HKDF.
- **Speaker Notes:**
  > "A key question for our project evaluation is: Does the experimental data support a practical 4 KiB (32,768-bit) PUF response?
  >
  > Our analysis confirms:
  > - PUF-C alone (16 KiB raw) only yields up to 11,572 usable bits, so it cannot support 4 KiB by itself.
  > - PUF-A alone (80 KiB raw) provides 43,747 usable bits at 99.5%, supporting 4 KiB with 33% overhead.
  > - Combining PUF-A and PUF-C provides 52,587 usable bits at 99.5%, giving a generous 60.5% safety margin.
  >
  > Crucially, professors often ask: 'Why do you need a 4 KiB PUF response if the final key is only 256 bits?'
  > The answer is: 4 KiB refers to the raw PUF entropy material. Because raw SRAM has spatial min-entropy of ~0.68 bits/bit, and because error-correcting codes (BCH) consume parity helper data, a 4 KiB entropy pool ensures that we can comfortably generate multiple 256-bit cryptographic keys without compromising security."

---

### Slide 22: Intended Phase-2 Cryptographic Architecture
- **Slide Title:** Phase-2 Cryptographic Authentication Architecture
- **Category:** 21. Future Architecture
- **Content:**
  - End-to-End Workflow:
    - Enrollment: $\text{Gen}(R) \to (\text{Key } K, \text{Helper Data } W)$.
    - Field Reproduction: $\text{Rep}(R', W) \to \text{Error-Corrected Response } R$ using lightweight BCH(255, k, t) decoder.
    - Entropy Smoothing: $\text{HKDF-SHA256}(R, \text{Salt}) \to \text{256-bit Key } K$.
    - Mutual Handshake: Server Challenge Nonce $C \to \text{HMAC-SHA256}(K, C) \to \text{Server Verification}$.
  - Hardware Acceleration: Key loaded directly into ESP32 hardware crypto peripheral (`esp_crypto_lock`) and zeroized after handshake.
- **Speaker Notes:**
  > "In Phase 2, we will implement the full embedded cryptographic architecture shown on this slide.
  >
  > The pipeline operates in two phases:
  > 1. Factory Enrollment: We capture baseline SRAM readings, generate the device-specific stable-bit mask, and compute the Fuzzy Extractor helper data (syndrome W) using a lightweight BCH error-correcting code. The helper data is stored publicly.
  > 2. Real-Time Authentication: When the ESP32 powers up in the field, it reads its SRAM, applies its mask, and uses the reproduction algorithm Rep(R', W) to correct any residual bit flips.
  > Next, HKDF-SHA256 smooths the entropy into a uniform 256-bit symmetric key.
  > When the server sends a random nonce challenge C, the ESP32 computes HMAC-SHA256(K, C) using its on-chip hardware crypto accelerator and returns the response. The key is immediately wiped from memory.
  >
  > This ensures mutual authentication with zero stored keys on the IoT device."

---

### Slide 23: Limitations & Phase-2 Engineering Roadmap
- **Slide Title:** Phase-1 Limitations & Phase-2 Engineering Roadmap
- **Category:** 22. Limitations & Roadmap
- **Content:**
  - Phase-1 Limitations: 9 physical devices, ambient room temperature (~25°C), fixed nominal 3.3V power, offline post-processing simulation.
  - Phase-2 Engineering Roadmap:
    1. Firmware Fuzzy Extractor: Implement BCH(255, k, t) decoder in C++ firmware.
    2. Environmental Chamber Sweeps: Measure worst-case BER under thermal swings ($-40^\circ\text{C}$ to $+85^\circ\text{C}$) and voltage droops ($3.0\text{V}$ to $3.6\text{V}$).
    3. Hardware Crypto Binding: Implement live mutual challenge-response protocol over MQTT/TLS.
    4. Population Scaling: Expand testing to additional fabrication lots.
- **Speaker Notes:**
  > "To ensure scientific rigor, we have documented all experimental limitations alongside our Phase-2 roadmap.
  >
  > Limitations of Phase 1:
  > 1. Cohort size: 9 chips tested.
  > 2. Environment: Room temperature (~25°C) and nominal 3.3V power.
  > 3. Aging: Silicon degradation over 10-year periods was not modeled.
  > 4. Offline verification: Authentication was simulated on recorded binaries.
  >
  > Our Phase-2 Roadmap directly addresses these limitations:
  > - Step 1: Implement an on-chip Fuzzy Extractor (BCH decoder) in C++ firmware.
  > - Step 2: Test the chips inside a thermal chamber from -40°C to +85°C to measure environmental BER under hostile conditions.
  > - Step 3: Deploy the live challenge-response protocol over MQTT/TLS using the ESP32's built-in hardware crypto accelerators.
  > - Step 4: Expand the device cohort to test additional wafer lots."

---

### Slide 24: Phase-1 Conclusion & Evaluation Summary
- **Slide Title:** Phase-1 Conclusion: Feasibility Confirmed & Ready for Phase 2
- **Category:** 23. Conclusion
- **Content:**
  - Feasibility Confirmed: Uninitialized SRAM in COTS ESP32 microcontrollers exhibits substantial device-specific, repeatable behavior suitable as a hardware PUF primitive.
  - Robust Dataset: 9,000 valid readings across 9 boards (7.08 billion bits) with 100% integrity.
  - Uniqueness: Average inter-device HD is $49.57\%$ across 72M comparisons (near-ideal 50%).
  - Noise Mitigation: Stable-bit masking at $\ge 99.50\%$ suppresses BER from $5.84\%$ to $0.0418\%$ ($>139\times$ reduction) while retaining 52,587 usable bits ($60.5\%$ surplus for 4 KiB).
  - Authentication: 0.0000% observed EER, 1.0000 ROC AUC, 49.2% separation gap.
  - Phase-2 Readiness: Empirical evidence fully justifies advancing to firmware Fuzzy Extractor development and thermal chamber testing.
- **Speaker Notes:**
  > "In conclusion, Phase 1 of our B.Tech project has achieved all of its core objectives.
  >
  > We have experimentally proven that uninitialized SRAM in commercial ESP32 microcontrollers provides a reliable, unclonable silicon fingerprint:
  > - Inter-device uniqueness is near-ideal at 49.57%.
  > - Raw intra-device noise of 5.84% is successfully suppressed to 0.0418% using stability masking.
  > - Combined memory regions provide over 52,500 usable stable bits, comfortably exceeding our 4 KiB requirement.
  > - Authentication simulation demonstrated perfect separation with zero observed errors.
  >
  > The empirical evidence strongly justifies advancing to Phase 2, where we will build the firmware Fuzzy Extractor, derive live 256-bit cryptographic keys, and conduct environmental stress testing.
  >
  > Thank you very much. I am now ready to answer questions from the committee."

---

# PART 2: Comprehensive Evaluation Q&A (Questions the Professor May Ask)

This section provides technically rigorous, defensible answers to the 11 most critical questions professors and technical evaluators are likely to ask.

---

### 1. Why SRAM? Why not Ring Oscillators, Arbiter PUFs, or Butterfly PUFs?
- **Answer:**
  > "Ring Oscillator (RO) and Arbiter PUFs require custom digital logic or FPGA reconfigurability that is not available on standard commercial microcontrollers. Butterfly PUFs require cross-latching logic cells that cannot be instantiated on fixed COTS silicon.
  >
  > In contrast, standard 6T SRAM is already present on virtually every microcontroller (such as the 520 KiB SRAM on the ESP32). Utilizing uninitialized SRAM startup states allows us to create a Physical Unclonable Function with **zero additional silicon area and zero added hardware cost**, making it immediately deployable across existing commercial IoT hardware."

---

### 2. Why ESP32 specifically?
- **Answer:**
  > "The Espressif ESP32-WROOM-32 is one of the world's most widely deployed commercial IoT microcontrollers. It features:
  > 1. A mature 40nm TSMC CMOS fabrication process with high-density SRAM arrays.
  > 2. Deep-sleep power domain architecture that allows fully discharging SRAM rails to 0V.
  > 3. Built-in hardware cryptographic accelerators (AES, SHA, HMAC) that can directly consume the extracted PUF key.
  > 4. Unique factory eFuse MAC addresses that enable permanent ground-truth tracking for multi-device experiments."

---

### 3. Why did you use deep sleep instead of software reset or external power cycling?
- **Answer:**
  > "When an ESP32 performs a software reset (`esp_restart()`), the internal power rails remain energized ($V_{DD} = 3.3\text{V}$), preserving residual charges in the SRAM cell capacitances and causing data persistence.
  >
  > In deep sleep, the power management unit (RTC controller) cuts power to the digital core and SRAM domains. Over the configured sleep period, all cell capacitances fully discharge to 0V. When the chip wakes up, power ramps from absolute zero, triggering an authentic physical race condition. Deep sleep allows fully automated, reproducible power cycling without needing external mechanical relays."

---

### 4. Why 1,000 readings per device? Is that statistically necessary?
- **Answer:**
  > "Yes. To evaluate strict stability thresholds like 99.90% (1 flip in 1,000 boots) or 99.99% (0 flips in 1,000 boots), a sample size of $N=1,000$ power cycles is mathematically required to avoid discretization noise.
  >
  > Furthermore, for 1,000 readings per device, the number of pairwise intra-device evaluations is $\binom{1000}{2} = 499,500$ pairs per chip ($4,495,500$ pairs across 9 chips). For 36 device pairs, cross-device comparisons total $36 \times 1,000 \times 1,000 = 36,000,000$ comparisons per region. This large statistical sample ensures that our variance and Bit Error Rate estimates have narrow confidence intervals."

---

### 5. Why is the raw intra-device Hamming Distance approximately 5.8%?
- **Answer:**
  > "In an SRAM array, transistor threshold voltage mismatch $\Delta V_{\text{th}}$ follows a normal Gaussian distribution centered at zero.
  > - Cells with large $\Delta V_{\text{th}}$ are strongly biased and power up to the same state 100% of the time.
  > - However, approximately 5–10% of SRAM cells happen to have near-zero $\Delta V_{\text{th}}$ (the inverters are nearly identical).
  >
  > For these weakly-biased cells, minute ambient thermal noise ($kT/C$) and power rail ramp transients determine which inverter wins the race. This thermal stochasticity produces a baseline physical noise rate of $\approx 5.84\%$, which is standard for unassisted COTS SRAM PUFs."

---

### 6. Why is the raw inter-device Hamming Distance approximately 49.6% instead of exactly 50.0%?
- **Answer:**
  > "Theoretical 50.00% Hamming distance assumes two completely uncorrelated Bernoulli trials with $p=0.5$.
  >
  > In physical silicon, while most cells are independent, a very small percentage of cells share minor layout-induced electrical biases (such as power routing asymmetric parasitics, well-proximity effects, or wordline capacitance matching). In our dataset, this produces a minor systematic offset of $-0.43\%$, yielding an observed inter-device HD of $49.57\%$ in PUF-A and $49.60\%$ in PUF-C across 72 million comparisons—confirming strong empirical uniqueness."

---

### 7. Why does stable-bit filtering work so effectively?
- **Answer:**
  > "Stable-bit selection works because the underlying silicon cells fall into two distinct physical categories:
  > 1. Strongly-biased cells with large $|\Delta V_{\text{th}}| \gg \sigma_{\text{thermal}}$, which latch deterministically every time.
  > 2. Weakly-biased cells with $|\Delta V_{\text{th}}| \approx 0$, which fluctuate randomly.
  >
  > By observing the cells over enrollment readings and generating a stability mask (e.g., $S_i \ge 99.50\%$), we systematically discard the noisy cells while retaining the deterministic cells. Because the strong bias is physically permanent to that specific silicon die, filtering suppresses the Bit Error Rate by over $139\times$ (from $5.84\%$ to $0.0418\%$) without degrading inter-chip uniqueness."

---

### 8. If EER is 0.0000% and AUC is 1.0, why can't we claim 'guaranteed zero-error security'?
- **Answer:**
  > "Because an EER of 0.0000% represents zero observed errors under our specific laboratory experimental conditions (room temperature $\approx 25^\circ\text{C}$, nominal $3.3\text{V}$ power supply, 9 physical devices).
  >
  > In a real-world deployment, IoT devices will experience severe temperature swings ($-40^\circ\text{C}$ to $+85^\circ\text{C}$) and battery voltage droop ($3.0\text{V}$ to $3.6\text{V}$). Temperature alters carrier mobility and threshold voltages, which can cause weakly-biased stable cells to flip. Claiming 'guaranteed zero error' would be scientifically inaccurate; instead, the system requires a Fuzzy Extractor with error-correcting codes to handle environmental drift in Phase 2."

---

### 9. Why is the PUF response size (4 KiB vs. 8 KiB) not yet permanently frozen?
- **Answer:**
  > "In Phase 1, we evaluated a conservative population-wide intersection mask where all devices share identical physical SRAM locations, which yields 52,587 usable bits at 99.5% (comfortably supporting 4 KiB, but marginal for 8 KiB).
  >
  > However, in our intended Phase-2 architecture, each device will use its own **device-specific enrollment mask**. Analysis 05 proved that individual ESP32 devices possess over **440,000 stable bits** (67.2% of SRAM).
  > Therefore, the final response size (4 KiB, 8 KiB, or larger) will be selected in Phase 2 based on:
  > 1. Error-correcting code (BCH) parity overhead under $-40^\circ\text{C}$ to $+85^\circ\text{C}$ thermal stress.
  > 2. SRAM memory consumption constraints in user firmware.
  > 3. Execution time of the on-chip syndrome decoder."

---

### 10. Why does Phase 2 require a Fuzzy Extractor and Error Correction if we already have stable bits?
- **Answer:**
  > "Cryptographic algorithms (such as AES-256 or HMAC-SHA256) are strictly brittle: even a single-bit flip out of 256 bits changes the ciphertext/hash completely (the avalanche effect), causing authentication to fail.
  >
  > Even with a stability mask at 99.5%, the inherent BER is $0.0418\%$ (1 flip per 2,392 bits). Under thermal stress, the error rate may rise to $0.5\% - 1.0\%$.
  >
  > A Fuzzy Extractor implements a two-stage mechanism:
  > 1. Error Correction (e.g. $BCH(255, k, t)$ code): Corrects the $0.5\%$ physical bit flips using publicly stored helper data (syndrome $W$) without leaking the key.
  > 2. Entropy Extractor (HKDF-SHA256): Smooths the corrected response into a uniform, full-entropy 256-bit symmetric key."

---

### 11. Why is the distinction between 'Individual-Device Stability' and 'Population Intersection Stability' so important?
- **Answer:**
  > "This is the most critical architectural distinction in our project:
  > - **Population Intersection Stability (Analysis 08/09):** Requires a bit to be stable on ALL 9 chips simultaneously in the exact same physical SRAM cell. At 99.5%, this yields **52,587 bits**.
  > - **Individual-Device Stability (Analysis 05):** Requires a bit to be stable only on the specific physical chip where it resides. On any individual ESP32, over **440,000 bits** are 100% stable.
  >
  > In production IoT authentication, each device is provisioned with its own unique enrollment mask during manufacturing. Therefore, our system is NOT limited to 52,587 bits; each chip has access to over 440,000 stable bits, providing immense headroom for security."

---

# Summary of Deliverables Created

1. **PowerPoint Presentation:** [`ESP32_SRAM_PUF_Phase1_Technical_Presentation.pptx`](file:///c:/Users/ayush/Imp%20Docs/Networking/BTP/ESP32_PUF_Experiment/ESP32_SRAM_PUF_Phase1_Technical_Presentation.pptx) (24 16:9 widescreen slides with embedded charts, cards, structured tables, and integrated speaker notes).
2. **Companion & Viva Guide:** [`presentation_transcript_and_speaker_notes.md`](file:///c:/Users/ayush/Imp%20Docs/Networking/BTP/ESP32_PUF_Experiment/results/13_Integrative_Analysis/presentation_transcript_and_speaker_notes.md) (this complete transcript, master table, and 11-question evaluation defense guide).
3. **Master Integrative Analysis Directory:** [`results/13_Integrative_Analysis/`](file:///c:/Users/ayush/Imp%20Docs/Networking/BTP/ESP32_PUF_Experiment/results/13_Integrative_Analysis) containing all 8 audit reports and raw metric datasets.
