# ESP32 SRAM-PUF Hardware Root of Trust — Project Structure Guide

This project is organized into two primary subsystems that connect hardware **SRAM-PUF characterization and region extraction** (`ESP32_PUF_Experiment_Software/`) with a **centralized hardware-backed authentication stack** (`Authentication_Software/`).

---

## Top-Level Repository Layout

```text
.
├── ESP32_PUF_Experiment_Software/   # Part 1: PUF Research, Acquisition, Analysis & 2 KiB Mask Extraction
│   ├── acquisition/                 # Preflight & automated deep-sleep / software-reset runners
│   ├── analysis/                    # Statistical, entropy, thermal & authentication benchmark scripts
│   ├── common/                      # Frozen v2.3 memory map & shared path constants (config.py)
│   ├── firmware_reference/          # Frozen v2.3 ESP32 acquisition sketch, SHA-256 package & puf_2kb_mask.h
│   ├── protocol/                    # Binary UART framing (22-byte header + CRC32) & MAC device registry
│   ├── research/                    # Memory reconnaissance, linker audits, boot analysis & history
│   ├── results/                     # Characterization reports, plots, summaries & extracted 2 KiB PUF masks
│   ├── tests/                       # Protocol framing, CRC32 & hardware diagnostic tests
│   ├── tools/                       # SHA-256 precompiled flasher (flash_v23.py), layout & presentation tools
│   ├── visualization/               # PUF distribution & stability plotting utilities
│   ├── README.md                    # Operational manual for PUF characterization & pipeline
│   ├── requirements.txt             # Python dependencies (pyserial, numpy, matplotlib)
│   └── run_puf_pipeline.py          # Unified end-to-end Stages 1–6 automated PUF extraction pipeline
│
├── Authentication_Software/         # Part 2: Hardware-Backed OIDC + PUF Authentication System
│   ├── idp-server/                  # Flask OIDC + PKCE Identity Provider & TLS 1.3 WSS Gateway
│   ├── idp-web/                     # IDP login discovery UI & device registry/audit console
│   ├── demo-website/                # Sample Relying Party portal ("Sign in with PUF")
│   ├── browser-extension/           # Chrome Manifest V3 extension + Native Messaging bridge
│   ├── local-authenticator/         # Native desktop authenticator agent & USB-UART ESP32 bridge
│   ├── esp32-authenticator/         # ESP32 C firmware (PUF capture, Fuzzy Extractor, ECDSA P-256) + PTY simulator
│   ├── shared-protocol/             # Protocol spec, schemas & btp3_proto shared Python library
│   ├── scripts/                     # Local PKI setup, native host installer, demo runner & integration tests
│   ├── docs/                        # Master architecture & verification documentation
│   ├── README.md                    # Authentication Software setup & quick-start guide
│   └── BTP3_BUILD.md                # Python virtual environment & dependency build guide
│
├── data_v2/                         # Raw physical PUF captures (excluded via .gitignore for GitHub/security)
├── .gitignore                       # Root ignore rules (raw captures, virtualenvs, caches, logs, .npy/large CSVs)
├── PROJECT_STRUCTURE.md             # This repository architecture map
└── README.md                        # Top-level overview of both subsystems
```

---

## Two-Part Architecture Summary

### Part 1 — PUF Research, Characterization & Extraction (`ESP32_PUF_Experiment_Software/`)
- **Firmware Isolation (`v2.3`):** Isolates `96 KiB` (`PUF-A` `80 KiB` at `0x3FFC71F8–0x3FFDB1F8` + `PUF-C` `16 KiB` at `0x3FFB9A20–0x3FFBDA20`) in DRAM SRAM2 via linker `(NOLOAD)` and `SOC_RESERVE_MEMORY_REGION`, while excluding IRAM (`PUF-B`).
- **Evidence & Results (`research/` & `results/`):** Stores memory reconnaissance logs, 9-board uniqueness/entropy/authentication benchmark plots and JSON summaries (`01`–`13`), temperature sweep analysis (`25°C–50°C` on `device_02`), and extracted provisioning outputs (`optimal_8kb_window.json`, `puf_2kb_selected_addresses.csv`, `puf_2kb_mask.h`, `puf_2kb_mask.bin`).
- **Offline / Live Extraction:** Running `python ESP32_PUF_Experiment_Software/run_puf_pipeline.py --mode offline --device device_02 --region A` reads raw binaries from root `data_v2/` (when present locally) and writes results to `ESP32_PUF_Experiment_Software/results/`.

### Part 2 — Centralized Hardware Authentication (`Authentication_Software/`)
- Consumes the extracted PUF region and runs **OIDC + PKCE**, **TLS 1.3 + RFC 9180 HPKE** challenge sealing, **Chrome Native Messaging**, and on-device **code-offset Fuzzy Extraction + HKDF-SHA256 + ECDSA P-256** signing without storing secret keys at rest in flash.
- See `Authentication_Software/README.md` and `Authentication_Software/BTP3_BUILD.md` for local test execution (`scripts/run_integration_tests.py`) and demonstration launch (`scripts/run_demo.py`).
