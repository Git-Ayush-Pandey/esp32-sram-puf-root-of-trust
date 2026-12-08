# ESP32 SRAM-PUF Analysis Pipeline Dependency Map

## 1. Pipeline Architecture Overview

The ESP32 SRAM-PUF characterization framework comprises 12 distinct analysis stages. The pipeline processes raw SRAM startup binaries captured from 9 physical ESP32 microcontrollers across 1,000 deep-sleep cycles per device (9,000 total captures, 96 KiB per capture = 786,432 bits).

```mermaid
graph TD
    subgraph Raw_Data [Frozen Experimental Dataset]
        RAW[data_v2/ : 9 devices × 1000 readings<br/>PUF-A: 80 KiB | PUF-C: 16 KiB]
    end

    subgraph Independent_Analyses [Phase 1: Unfiltered Baseline Characterization]
        A01[Analysis 01: Data Integrity]
        A02[Analysis 02: Raw Response Statistics]
        A03[Analysis 03: Intra-Device Hamming Distance]
        A04[Analysis 04: Inter-Device Hamming Distance]
        A05[Analysis 05: Bit Stability Analysis]
        A06[Analysis 06: Bit Bias & Uniformity]
        A07[Analysis 07: Entropy & Min-Entropy]
        A08[Analysis 08: Population Bit-State Analysis]
    end

    subgraph Selection_Stage [Phase 2: Stable-Bit Mask Generation]
        A09[Analysis 09: Stable-Bit Selection<br/><i>Exports: common_all_devices_mask.npy</i>]
    end

    subgraph Downstream_Evaluation [Phase 3: Filtered Response & Authentication]
        A10[Analysis 10: Filtered PUF Characterization]
        A11[Analysis 11: Authentication Simulation]
    end

    subgraph Synthesis_Stage [Phase 4: Summary & Verification]
        A12[Analysis 12: Final PUF Summary<br/><i>Integrity & Consistency Check</i>]
    end

    RAW --> A01
    RAW --> A02
    RAW --> A03
    RAW --> A04
    RAW --> A05
    RAW --> A06
    RAW --> A07
    RAW --> A08
    RAW --> A09

    RAW --> A10
    A09 -.->|Mask Artifacts| A10

    RAW --> A11
    A09 -.->|Mask Artifacts| A11

    A01 --> A12
    A02 --> A12
    A03 --> A12
    A04 --> A12
    A05 --> A12
    A06 --> A12
    A07 --> A12
    A08 --> A12
    A09 --> A12
    A10 --> A12
    A11 --> A12
```

---

## 2. Stage-by-Stage Dependency and Execution Matrix

| Stage | Script Name | Direct Data Inputs | Upstream Analysis Dependencies | Generated Artifacts / Exports | Execution Mode |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **01** | `data_integrity.py` | `data_v2/device_XX/deep_sleep/reading_XXXX/{A.bin,C.bin,metadata.json}` | None | `01_Data_Integrity/overall/overall_summary.json`, per-device CSVs | Independent |
| **02** | `raw_response_statistics.py` | `data_v2/` binaries | None | `02_Raw_Response_Statistics/overall/device_summary.csv`, JSON | Independent |
| **03** | `intra_device_hamming_distance.py` | `data_v2/` binaries | None | `03_Intra_Device_Hamming_Distance/overall/device_summary.csv`, JSON | Independent |
| **04** | `inter_device_hamming_distance.py` | `data_v2/` binaries | None | `04_Inter_Device_Hamming_Distance/overall/device_pair_summary.csv`, JSON | Independent |
| **05** | `bit_stability.py` | `data_v2/` binaries | None | `05_Bit_Stability/overall/device_summary.csv`, JSON | Independent |
| **06** | `bit_bias.py` | `data_v2/` binaries | None | `06_Bit_Bias/overall/region_summary.csv`, per-region tables | Independent |
| **07** | `entropy_analysis.py` | `data_v2/` binaries | None | `07_Entropy/overall_region_summary.csv`, JSON | Independent |
| **08** | `population_bit_state.py` | `data_v2/` binaries | None | `08_Population_Bit_State/overall_summary.json`, per-region tables | Independent |
| **09** | `stable_bit_selection.py` | `data_v2/` binaries | None (Conceptually follows 05/08) | `09_Stable_Bit_Selection/PUF_{A,C}/threshold_{T}/common_all_devices_mask.npy`, summary CSVs | Independent Generator |
| **10** | `filtered_puf_characterization.py` | `data_v2/` binaries | **Analysis 09** (Bit Masks) | `10_Filtered_PUF/overall_threshold_comparison.csv`, per-threshold HD distributions | Downstream Consumer |
| **11** | `authentication_simulation.py` | `data_v2/` binaries | **Analysis 09** (Bit Masks) | `11_Authentication/overall_authentication_summary.csv`, ROC/AUC data | Downstream Consumer |
| **12** | `final_puf_summary.py` | None (reads result files only) | **Analyses 01 through 11** | `12_Final_PUF_Summary/final_summary.json`, `final_comparison_table.csv`, report | Aggregator & Auditor |

---

## 3. Critical Architectural Observations

1. **Independent Raw Processing:** Analyses 01 through 09 independently parse raw `.bin` files from `data_v2/`. None of Analyses 01–08 rely on intermediary cached outputs from another stage.
2. **Coupling at Stage 09 Mask Artifacts:** Analysis 09 acts as the authoritative mask generator, emitting `common_all_devices_mask.npy` files for thresholds {99.00%, 99.50%, 99.90%, 99.99%}. Analyses 10 and 11 strictly consume these `.npy` binary mask artifacts.
3. **Purity of Stage 12:** Analysis 12 performs zero raw computation; it functions strictly as a consistency auditor and meta-summarizer across the output artifacts of Analyses 01–11.
