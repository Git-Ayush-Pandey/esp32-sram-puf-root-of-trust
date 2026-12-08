# ESP32 SRAM-PUF Hardware Root of Trust & Authentication System

A two-part hardware-security repository combining **intrinsic ESP32 SRAM-PUF research, thermal characterization, and automated 2 KiB region extraction** with a **complete centralized hardware authentication stack**.

---

## Repository Structure

| Component | Path | Purpose |
| :--- | :--- | :--- |
| **Part 1: PUF Research & Extraction** | [`ESP32_PUF_Experiment_Software/`](ESP32_PUF_Experiment_Software/) | Firmware isolation (`v2.3`), UART acquisition pipeline, statistical/entropy/thermal analysis, `research/` evidence, and `results/` (`puf_2kb_mask.h`/`.bin`) |
| **Part 2: Authentication Software** | [`Authentication_Software/`](Authentication_Software/) | OIDC + PKCE IDP, TLS 1.3 + HPKE gateway, Relying Party demo, Chrome MV3 extension, Local Authenticator, ESP32 C firmware & PTY simulator |
| **Architecture Guide** | [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) | Complete directory map & module guide |
| **Raw Hardware Captures** | `data_v2/` *(gitignored locally)* | Raw binary SRAM dumps (`A.bin`, `C.bin`) across boards & thermal sweeps — excluded from Git for repository size and PUF privacy |

---

## 1. Part 1 — PUF Research, Characterization & 2 KiB Extraction (`ESP32_PUF_Experiment_Software/`)

### Frozen v2.3 DRAM Allocation (`ESP32-D0WDQ6`)

| Region | Address Range | Size | Physical Memory | Protection | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PUF-A** | `0x3FFC71F8` – `0x3FFDB1F8` | `80 KiB` (`655,360` bits) | DRAM SRAM2 | Linker `(NOLOAD)` + `SOC_RESERVE_MEMORY_REGION` | **ACTIVE** |
| **PUF-B** | `0x40094000` – `0x4009C000` | `32 KiB` (`262,144` bits) | IRAM SRAM1 | Linker `(NOLOAD)` | **DISCARDED** |
| **PUF-C** | `0x3FFB9A20` – `0x3FFBDA20` | `16 KiB` (`131,072` bits) | DRAM SRAM2 | Linker `(NOLOAD)` + `SOC_RESERVE_MEMORY_REGION` | **ACTIVE** |

### Quick Commands (Part 1)
```powershell
cd ESP32_PUF_Experiment_Software
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Flash frozen SHA-256-verified v2.3 firmware (requires connected ESP32)
python tools\flash_v23.py --port COM3

# Run offline characterization + optimal 8 KiB -> 2 KiB mask extraction (requires local data_v2/)
python run_puf_pipeline.py --mode offline --device device_02 --region A --reuse-stability
```

- All reconnaissance evidence is stored under `ESP32_PUF_Experiment_Software/research/`.
- All plots, JSON summaries, markdown reports (`01_Data_Integrity` through `13_Integrative_Analysis`, plus `Device02_Temperature_PUF_Analysis`), and extracted provisioning headers (`puf_2kb_mask.h`, `puf_2kb_mask.bin`) are stored under `ESP32_PUF_Experiment_Software/results/`.

---

## 2. Part 2 — Authentication Software (`Authentication_Software/`)

End-to-end hardware authentication system built around the extracted ESP32 SRAM-PUF region:
- **OIDC + PKCE Identity Provider & Web Console:** `idp-server/`, `idp-web/`
- **Participating Relying Party:** `demo-website/` (*Sign in with PUF*)
- **Browser & Desktop Bridge:** `browser-extension/` (Chrome MV3) + `local-authenticator/` (Native Messaging + USB-UART)
- **ESP32 Firmware & Hardware Simulator:** `esp32-authenticator/` (code-offset Fuzzy Extractor, HKDF-SHA256, ECDSA P-256, physical user-presence flow, POSIX PTY simulator)

### Quick Commands (Part 2)
See [`Authentication_Software/README.md`](Authentication_Software/README.md) and [`Authentication_Software/BTP3_BUILD.md`](Authentication_Software/BTP3_BUILD.md):
```bash
cd Authentication_Software
python -m venv .venv
# Install flask cryptography requests pyserial, then run tests / demo:
.venv/bin/python scripts/run_integration_tests.py
.venv/bin/python scripts/run_demo.py
```
