# Production Acquisition Workflow — Frozen v2.3 Firmware / 96 KiB SRAM-PUF / 10 Boards × 1,000 Deep-Sleep Readings

> **Authoritative Operational Manual for Fresh ESP32 Onboarding and Data Collection**  
> *Target Hardware:* ESP32 Classic (`ESP32-D0WDQ6` rev v1.1)  
> *Firmware Identity:* `esp32_puf_acquisition_v2.3_96k`  
> *Certified SRAM Allocation:* 96 KiB (80 KiB PUF-A + 16 KiB PUF-C) in DRAM SRAM2  
> *Campaign Scope:* 10 Physical Boards × 1,000 Deep-Sleep Readings per Board  

---

## 1. Quick Workflow Overview

```text
NEW FRESH ESP32
       │
       ▼
1. Plug in USB cable & identify assigned COM port (e.g. COM3)
       │
       ▼
2. Activate Python environment & enter software directory:
   .\.venv\Scripts\Activate.ps1
   cd ESP32_PUF_Experiment_Software
       │
       ▼
3. Flash frozen, SHA-256 verified v2.3 firmware package:
   python tools\flash_v23.py --port COM3
       │
       ▼
4. Run automated 5-stage qualification preflight:
   python -m acquisition.device_preflight --port COM3
       │
   ┌───┴───┐
 FAIL     PASS
   │       │
  STOP     ▼
5. Optional smoke test (4 readings, 2-batch, 10s rest):
   python -m acquisition.acquire_deep_sleep --port COM3 --count 4 --batch-size 2 --batch-rest 10
       │
       ▼
6. Run full 1,000-reading acquisition campaign:
   python -m acquisition.acquire_deep_sleep --port COM3 --count 1000
   (Standardized: 3s deep sleep, 50 readings per batch, 120s duty-cycle rest)
       │
       ▼
7. Verify generated dataset in data_v2/device_XX/deep_sleep/
```

> [!CAUTION]
> **MANDATORY GATE**: If `device_preflight.py` fails on any stage, **STOP IMMEDIATELY**. Do NOT start acquisition, do NOT modify linker scripts, and do NOT attempt to rebuild firmware. Follow the troubleshooting section.

---

## 2. Frozen Architectural Specifications

The production firmware and physical memory map are **strictly frozen**. All 10 boards are identical `ESP32-D0WDQ6` chips. Memory reconnaissance was already proven during research and must **never** be repeated per board.

### Physical Memory Allocation:
| Region | Start Address | End Address | Size (Bytes) | Size (KiB) | Total Bits | Physical Area | Protection Mechanism | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PUF-A** | `0x3FFC71F8` | `0x3FFDB1F8` | 81,920 B | 80 KiB | 655,360 bits | DRAM SRAM2 | Linker NOLOAD + `SOC_RESERVE_MEMORY_REGION` | **ACTIVE** |
| **PUF-B** | `0x40094000` | `0x4009C000` | 32,768 B | 32 KiB | 262,144 bits | IRAM SRAM1 | Linker NOLOAD | **DISCARDED** |
| **PUF-C** | `0x3FFB9A20` | `0x3FFBDA20` | 16,384 B | 16 KiB | 131,072 bits | DRAM SRAM2 | Linker NOLOAD + `SOC_RESERVE_MEMORY_REGION` | **ACTIVE** |
| **TOTAL** | — | — | **98,304 B** | **96 KiB** | **786,432 bits** | DRAM Only | Dual-Tier Linker + Heap Isolation | **v2.3 CERTIFIED** |

- **Region B Removal Rationale**: Region B was located in instruction RAM (IRAM0 / SRAM1) which hosts kernel interrupt vectors and flash cache page handlers. Attempting fragmented IRAM heap exclusions caused boot assertion faults. Region B was permanently removed; production uses exclusively DRAM regions A and C.
- **Dynamic Heap Isolation**: FreeRTOS heap allocator (`heap_caps_init()`) permanently excludes PUF-A and PUF-C via `SOC_RESERVE_MEMORY_REGION`, guaranteeing that firmware runtime memory operations never touch PUF cells.

---

## 3. Repository Structure

```text
.
├── data_v2/                             # Master experimental dataset repository (gitignored)
│   ├── device_registry.json             # eFuse MAC-to-DeviceID mapping registry
│   ├── measurement_counter.json         # Persistent globally sequential measurement counter
│   ├── device_01/                       # Dataset for Board 1 (deep_sleep & software_reset)
│   └── ...                              # device_02 through device_09
├── Authentication_Software/             # Hardware-backed OIDC + PUF Authentication System
├── PROJECT_STRUCTURE.md                 # Root architecture & directory guide
├── README.md                            # Root repository overview
└── ESP32_PUF_Experiment_Software/       # ACTIVE CODEBASE (Working Directory)
    ├── research/                        # Historical memory reconnaissance logs & memory maps
    ├── results/                         # Analysis outputs, plots, summaries & 2 KiB masks
    ├── acquisition/                     # Production acquisition & preflight scripts
    │   ├── acquire_deep_sleep.py        # 1,000-reading batched deep-sleep runner
    │   ├── acquire_software_reset.py    # Baseline software-reset control runner
    │   ├── acquisition_common.py        # Atomic saving, validation & measurement IDs
    │   ├── device_preflight.py          # 5-stage qualification gate
    │   └── serial_client.py             # Binary framing client & DeviceInfo decoder
    ├── common/                          # Global configuration constants
    │   └── config.py                    # Fixed addresses, sizes, baud rate, and paths
    ├── firmware_reference/              # Reference firmware & immutable binary package
    │   ├── approved_v23/                # FROZEN v2.3 PRECOMPILED BINARIES
    │   │   ├── puf_acquisition_sketch.ino.bin          # Application binary (279,600 B)
    │   │   ├── puf_acquisition_sketch.ino.bootloader.bin # Second-stage bootloader (24,992 B)
    │   │   ├── puf_acquisition_sketch.ino.partitions.bin # Partition table (3,072 B)
    │   │   ├── puf_acquisition_sketch.ino.merged.bin   # Merged flash image (4,194,304 B)
    │   │   ├── puf_acquisition_sketch.ino.elf          # ELF debug executable
    │   │   ├── puf_acquisition_sketch.ino.map          # Linker map file
    │   │   └── sha256sums.txt                          # Cryptographic SHA-256 manifest
    │   ├── puf_acquisition_sketch/      # C++ source code & linker scripts (frozen)
    │   └── puf_mask_output/             # Provisioning C mask header (.h) & JSON summary
    ├── protocol/                        # Binary framing and device registry logic
    │   ├── device_registry.py           # eFuse MAC address mapper
    │   └── framing.py                   # Protocol v2 binary frame packing & CRC32
    ├── tools/                           # Host utilities
    │   └── flash_v23.py                 # Immutable precompiled binary flasher
    ├── tests/                           # Unit and diagnostic tests
    ├── analysis/                        # Downstream statistical analysis suite
    ├── visualization/                   # Plotting and figure generation scripts
    ├── run_puf_pipeline.py              # Unified Stages 1–6 PUF extraction pipeline
    ├── requirements.txt                 # Python dependencies
    └── README.md                        # This operational manual
```

---

## 4. Hardware Requirements & Setup

### Required Equipment:
1. **Target Microcontroller**: ESP32 Classic DevKit board (`ESP32-D0WDQ6` dual-core Xtensa LX6).
2. **USB Cable**: High-quality Micro-USB data cable (ensure it carries data, not power-only).
3. **Host Computer**: Windows 10/11 PC with PowerShell.
4. **USB-UART Driver**: Silicon Labs CP210x or WCH CH340 USB-to-UART Bridge VCP Driver.

### Physical Connection:
- Connect the ESP32 board directly to a USB port on your PC (avoid unpowered USB hubs).
- When powered, the red `PWR` LED illuminates steadily.
- The onboard `EN` (Reset) and `BOOT` (GPIO0) buttons are used for bootloader recovery if needed.

---

## 5. Prerequisites & First-Time PC Setup

Run PowerShell as a normal user.

### Step 1: Verify Python (3.10+)
```powershell
python --version
```
*Expected Output:* `Python 3.10.x` (or 3.11.x, 3.12.x).

### Step 2: Set Execution Policy (if script execution is disabled)
If PowerShell blocks virtual environment activation scripts, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 3: Create & Activate Virtual Environment (First Time Only)
From the repository root `ESP32_PUF_Experiment`:
```powershell
# Create .venv if not already present
python -m venv .venv

# Activate environment
.\.venv\Scripts\Activate.ps1
```
*Prompt will change to include `(.venv)`.*

### Step 4: Install Required Packages
```powershell
pip install -r ESP32_PUF_Experiment_Software\requirements.txt
```
*Packages installed:* `pyserial>=3.5`, `numpy>=1.24`, `matplotlib>=3.7`.

### Step 5: Verify Arduino CLI (for flashing tool)
The flasher `flash_v23.py` utilizes `arduino-cli.exe` bundled with Arduino IDE 2.x or installed locally. Check detection:
```powershell
python -c "import pathlib, os; p = pathlib.Path.home() / 'AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'; print('Arduino CLI Available:', p.exists())"
```
*Expected Output:* `Arduino CLI Available: True`.

---

## 6. Correct Working Directory

> [!IMPORTANT]
> **Always change into `ESP32_PUF_Experiment_Software` before running Python acquisition modules.**

```powershell
# From project root:
cd ESP32_PUF_Experiment_Software
```

To verify your working directory in PowerShell:
```powershell
Get-Location
```
*Output must end with:* `\ESP32_PUF_Experiment\ESP32_PUF_Experiment_Software`.

---

## 7. Discovering the ESP32 COM Port

Every time you plug in a board, determine its COM port:

### Option A: PowerShell Query
```powershell
Get-CimInstance Win32_SerialPort | Select-Object DeviceID, Description, Caption
```
*Example Output:*
```text
DeviceID Description                      Caption
-------- -----------                      -------
COM3     Silicon Labs CP210x USB to UART  Silicon Labs CP210x USB to UART Bridge (COM3)
```

### Option B: Disconnect / Reconnect Method
1. Run `Get-CimInstance Win32_SerialPort` and note existing COM ports.
2. Plug in the new ESP32 board.
3. Run `Get-CimInstance Win32_SerialPort` again; the newly appeared port (e.g. `COM4`, `COM5`) is your target.

> **Note:** Throughout this guide, replace `COM3` with the actual port assigned to your connected board.

---

## 8. Automatic Board Identification (eFuse MAC)

You do **not** need to manually track or name devices.
- Every ESP32 contains a factory-burned, globally unique 48-bit **eFuse MAC address** (e.g. `FC:E8:C0:E1:A5:EC`).
- The acquisition software automatically queries the MAC via binary `INFO` frames and registers it in `data_v2/device_registry.json`.
- The first newly detected board becomes `device_01`, the second becomes `device_02`, up to `device_10`.
- If an already registered board is reconnected, the software automatically matches its MAC and resumes that board's dataset.

---

## 9. Flashing the Frozen v2.3 Firmware

Upload the pre-compiled v2.3 binary package to the connected board:

```powershell
python tools\flash_v23.py --port COM3
```

### What `flash_v23.py` Does:
1. **Cryptographic Validation**: Reads `firmware_reference/approved_v23/sha256sums.txt` and computes SHA-256 hashes for all binary artifacts. If any file has been modified or corrupted, flashing is **aborted immediately**.
2. **Immutable Upload**: Uploads the precompiled binary directly using `arduino-cli upload --input-dir`. **It does not invoke compiler or linker scripts.**

### Expected Successful Output:
```text
======================================================================
ESP32 SRAM-PUF v2.3 PRECOMPILED FIRMWARE FLASHER
======================================================================
Firmware Dir : ...\firmware_reference\approved_v23
Target Port  : COM3
Board FQBN   : esp32:esp32:esp32
======================================================================
[1/2] Verifying SHA-256 cryptographic hashes of frozen binaries...
      [PASS] puf_acquisition_sketch.ino.bin (SHA-256 verified)
      [PASS] puf_acquisition_sketch.ino.bootloader.bin (SHA-256 verified)
      [PASS] puf_acquisition_sketch.ino.elf (SHA-256 verified)
      [PASS] puf_acquisition_sketch.ino.map (SHA-256 verified)
      [PASS] puf_acquisition_sketch.ino.merged.bin (SHA-256 verified)
      [PASS] puf_acquisition_sketch.ino.partitions.bin (SHA-256 verified)
      PASS - All approved binaries cryptographically verified.

[2/2] Uploading PRECOMPILED v2.3 binaries (no compilation)...
      CLI: C:\Users\...\arduino-cli.exe
Sketch uses 279344 bytes (21%) of program storage space. Maximum is 1310720 bytes.
Global variables use 22252 bytes (6%) of dynamic memory.

======================================================================
[PASS] FROZEN v2.3 FIRMWARE FLASHED SUCCESSFULLY
======================================================================
Next step: Run device preflight qualification:
    python -m acquisition.device_preflight --port COM3
```

---

## 10. Device Preflight Qualification (Mandatory Gate)

Run the automated 5-stage qualification test to certify the board before starting acquisition:

```powershell
python -m acquisition.device_preflight --port COM3
```

### The 5 Qualification Stages:
1. **Stage 1 (Communication)**: Opens UART at 115200 baud, sends `PING`, and waits for `READY` handshake.
2. **Stage 2 (Firmware Identity)**: Decodes `INFO` frame and verifies exact firmware string `esp32_puf_acquisition_v2.3_96k`.
3. **Stage 3 (Hardware SRAM Reservation)**: Validates that the device reports:
   - Region A: `0x3FFC71F8` (81,920 bytes / 80 KiB)
   - Region C: `0x3FFB9A20` (16,384 bytes / 16 KiB)
4. **Stage 4 (Full 96-KiB Readout)**: Issues `READ_ALL`, captures all 96 chunks ($80 \text{ A} + 16 \text{ C}$), verifies IEEE 802.3 CRC32 on every frame, and checks total byte count ($98,304$ B).
5. **Stage 5 (Deep Sleep & Timer Wakeup Cycle)**: Commands 3.0s deep sleep, disconnects, waits, reconnects, and verifies:
   - `sleep_counter` incremented by exactly 1
   - `wakeup_cause == 4` (`ESP_SLEEP_WAKEUP_TIMER`)
   - `reset_reason == 8` (`ESP_RST_DEEPSLEEP`)

### Expected PASS Output:
```text
======================================================================
ESP32 SRAM-PUF v2.3 DEVICE PREFLIGHT QUALIFICATION
======================================================================
Port             : COM3
Baud             : 115200
Expected firmware: esp32_puf_acquisition_v2.3_96k
PUF target size  : 98,304 bytes (80 KiB A + 16 KiB C)
======================================================================

[1/5] Connecting & waiting for READY handshake...
      PASS - READY received
[2/5] Reading device INFO & firmware identity...
      MAC      : FC:E8:C0:E1:A5:EC
      Revision : 1
      CPU      : 240 MHz
      Firmware : esp32_puf_acquisition_v2.3_96k
      PASS - Firmware identity verified
[3/5] Validating device-reported A/C memory layout...
      Reported Region A : 0x3FFC71F8 (81,920 B) | Expected: 0x3FFC71F8 (81,920 B)
      Reported Region C : 0x3FFB9A20 (16,384 B) | Expected: 0x3FFB9A20 (16,384 B)
      PASS - Hardware SRAM reservation confirmed (80 KiB A + 16 KiB C = 96 KiB)
[4/5] Testing complete 96-KiB READ_ALL readout...
      PASS - 96 frames reassembled with valid CRC32 (98,304 bytes total)
[5/5] Testing 1 deep-sleep / timer wakeup cycle (3.0s)...
      Sleep counter : 0 -> 1
      Wakeup cause  : 4 (Expected: 4)
      Reset reason  : 8 (Expected: 8)
      PASS - Deep sleep / timer wakeup verified

======================================================================
DEVICE PREFLIGHT PASSED
======================================================================
This ESP32 board is fully verified and ready for PUF acquisition.
```

---

## 11. PASS / FAIL Decision Matrix

| Preflight Result | Action | What to do |
| :--- | :--- | :--- |
| **`DEVICE PREFLIGHT PASSED`** | **PROCEED** | Run smoke test or proceed directly to 1,000-reading acquisition. |
| **`DEVICE PREFLIGHT FAILED`** | **STOP** | Do NOT acquire data. Check COM port, reflash with `flash_v23.py`, or replace USB cable. Do NOT modify source/linker code. |

---

## 12. Optional Smoke Test (Quick Verification)

Before launching the full 1,000-reading campaign on a newly setup PC, run a 4-reading mini test:

```powershell
python -m acquisition.acquire_deep_sleep --port COM3 --count 4 --batch-size 2 --batch-rest 10
```

### Expected Behavior:
1. Acquires Reading 1 (3s sleep) $\rightarrow$ saves `reading_0001`.
2. Acquires Reading 2 (3s sleep) $\rightarrow$ saves `reading_0002`.
3. Pauses for **10 seconds** duty-cycle rest:
   ```text
   -----------------------------------------------------------------
   [PAUSE] Batch of 2 readings complete in this session (Total: 2/4).
   Resting for 10 seconds to standardize operating duty cycle...
   -----------------------------------------------------------------
   ```
4. Acquires Reading 3 (3s sleep) $\rightarrow$ saves `reading_0003`.
5. Acquires Reading 4 (3s sleep) $\rightarrow$ saves `reading_0004`.
6. Acquisition finishes immediately without resting after Reading 4.

---

## 13. Full 1,000-Reading Acquisition Campaign

Launch the production acquisition campaign for the connected board:

```powershell
python -m acquisition.acquire_deep_sleep --port COM3 --count 1000
```

### Standardized Operating Timing:
- **Sleep Interval Between Readings**: Fixed **3.0 seconds** deep sleep.
- **Batch Size**: **50 readings** per active batch.
- **Duty-Cycle Rest**: **120 seconds** rest after each 50-reading batch to mitigate sustained operating thermal buildup.
- **Final Reading (1000)**: Stops immediately with **0 seconds** rest.

### Timeline Sequence:
```text
Reading 0001 -> Reading 0050 (3s sleep each)
   ↓
[PAUSE] Resting 120 seconds...
   ↓
Reading 0051 -> Reading 0100 (3s sleep each)
   ↓
[PAUSE] Resting 120 seconds...
   ↓
...
   ↓
Reading 0951 -> Reading 1000 (3s sleep each)
   ↓
COMPLETE (No rest after Reading 1000)
```

---

## 14. Interruption & Resumption Handling

If acquisition is interrupted at any point (e.g. accidental USB disconnect, user `Ctrl+C`, PC sleep):
1. **Zero Data Loss**: Every reading is written atomically to a temporary directory (`.reading_XXXX.tmp`) and only renamed to `reading_XXXX` once `A.bin`, `C.bin`, and `metadata.json` are completely saved and verified.
2. **Deterministic Resumption**: When you re-run the command:
   ```powershell
   python -m acquisition.acquire_deep_sleep --port COM3 --count 1000
   ```
   The script checks `data_v2/device_XX/deep_sleep/`, detects already valid readings (e.g. 342 valid), and seamlessly continues from reading 343 toward 1000.
3. **Session-Aware Batching**: The script tracks `acquired_this_run` in the active session, so you will always get exactly 50 newly acquired readings before each 120s rest, regardless of the starting reading index.

---

## 15. Dataset Structure & File Verification

All acquired data is stored in `data_v2/` under the device's assigned folder:

```text
data_v2/
├── device_registry.json               # Hardware eFuse MAC registry
├── measurement_counter.json           # Persistent globally sequential ID counter
└── device_01/                         # Device 1 Root Folder
    ├── metadata.json                  # Device summary & chip metadata
    └── deep_sleep/                    # Deep-sleep acquisition condition
        ├── reading_0001/
        │   ├── A.bin                  # Raw SRAM PUF-A binary (81,920 bytes)
        │   ├── C.bin                  # Raw SRAM PUF-C binary (16,384 bytes)
        │   └── metadata.json          # Reading telemetry, timestamps & CRC status
        ├── reading_0002/
        │   ├── A.bin
        │   ├── C.bin
        │   └── metadata.json
        └── ...
        └── reading_1000/
            ├── A.bin
            ├── C.bin
            └── metadata.json
```

### Critical File Size Specifications:
- `A.bin` **MUST be exactly 81,920 bytes** (80 KiB = 655,360 bits).
- `C.bin` **MUST be exactly 16,384 bytes** (16 KiB = 131,072 bits).
- Total raw bytes per reading: **98,304 bytes** (96 KiB = 786,432 bits).

> [!WARNING]
> Never edit, rename, or open `.bin` files in text editors. Raw binary integrity is essential for downstream PUF entropy analysis.

---

## 16. Persistent Measurement IDs

Every reading is tagged with a persistent, globally sequential `measurement_id` recorded in `data_v2/measurement_counter.json`.
- Measurement IDs increment monotonically across all readings and boards (e.g. 1, 2, 3 ... 10,000+).
- Provides an immutable audit trail linking each binary dump to the master acquisition timeline.

---

## 17. Software-Reset Baseline Control (Designated Control Board Only)

Deep sleep is the primary condition for the 10-board campaign. As an experimental control baseline, acquire 10 software-reset readings **only on the designated control board (device_01)**:

```powershell
python -m acquisition.acquire_software_reset --port COM3 --count 10
```

> **Do NOT run software-reset acquisition on all 10 boards** unless explicitly instructed by the project lead.

---

## 18. 10-Board Campaign Tracking Checklist

Print or follow this checklist for each of the 10 boards:

```text
[ ] 1. Plug in board via USB
[ ] 2. Find COM port: Get-CimInstance Win32_SerialPort
[ ] 3. Ensure environment is active: .\.venv\Scripts\Activate.ps1
[ ] 4. cd ESP32_PUF_Experiment_Software
[ ] 5. Flash firmware: python tools\flash_v23.py --port COMx
[ ] 6. SHA-256 hash check passes
[ ] 7. Run preflight: python -m acquisition.device_preflight --port COMx
[ ] 8. Preflight PASSES all 5 stages
[ ] 9. Run acquisition: python -m acquisition.acquire_deep_sleep --port COMx --count 1000
[ ] 10. Verify 1,000 reading directories created in data_v2/device_XX/deep_sleep/
[ ] 11. Unplug board and label physically with its Device ID
```

### Campaign Tracking Table Template:
| Board # | Physical Label / Serial | Assigned COM | eFuse MAC Address | Assigned Device ID | Preflight Status | 1,000 Readings Complete | Notes |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **01** | Reference Board | COM3 | `FC:E8:C0:E1:A5:EC` | `device_01` | `PASS` | `[X]` | Control board (has SW reset) |
| **02** | Board 2 | | | `device_02` | | `[ ]` | |
| **03** | Board 3 | | | `device_03` | | `[ ]` | |
| **04** | Board 4 | | | `device_04` | | `[ ]` | |
| **05** | Board 5 | | | `device_05` | | `[ ]` | |
| **06** | Board 6 | | | `device_06` | | `[ ]` | |
| **07** | Board 7 | | | `device_07` | | `[ ]` | |
| **08** | Board 8 | | | `device_08` | | `[ ]` | |
| **09** | Board 9 | | | `device_09` | | `[ ]` | |
| **10** | Board 10 | | | `device_10` | | `[ ]` | |

---

## 19. Troubleshooting Guide

| Issue / Symptom | Root Cause | Solution |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'serial'` | Python virtual environment not active. | Run `..\.venv\Scripts\Activate.ps1` from `ESP32_PUF_Experiment_Software`, or `.\.venv\Scripts\Activate.ps1` from project root. |
| `ModuleNotFoundError: No module named 'acquisition'` | Working directory is incorrect. | Run `cd ESP32_PUF_Experiment_Software` before executing module commands. |
| `[ERROR] arduino-cli executable could not be found` | Arduino IDE 2.x is not installed in standard path. | Ensure Arduino IDE 2.x is installed, or add `arduino-cli.exe` to your Windows `PATH`. |
| `[FAIL] SHA-256 integrity check failed` | A binary in `approved_v23/` was modified or corrupted. | Restore the original files from `firmware_reference/approved_v23/` or git checkout. Do not proceed with modified binaries. |
| `serial.serialutil.SerialException: could not open port` | Wrong COM port or port occupied by serial monitor. | Close Arduino Serial Monitor/PuTTY. Check COM port using `Get-CimInstance Win32_SerialPort`. |
| `ESP32 did not reconnect within 20 seconds` | USB cable disconnected, or board did not wake. | Check cable connection. Press `EN` button once. Rerun acquisition command (it will resume). |
| `Preflight FAIL: Firmware mismatch` | Board contains outdated or custom firmware. | Flash approved v2.3 firmware using `python tools\flash_v23.py --port COMx`. |
| `Preflight FAIL: Region mismatch` | Board running corrupted or non-v2.3 sketch. | Reflash using `flash_v23.py`. Do **not** modify linker scripts. |
| Script execution blocked by PowerShell policy | Windows Restricted Execution Policy. | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`. |

---

## 20. Strict Project Constraints ("DO NOT" List)

```text
❌ DO NOT modify linker scripts (puf_sram_v2.ld).
❌ DO NOT alter PUF-A (0x3FFC71F8) or PUF-C (0x3FFB9A20) base addresses or sizes.
❌ DO NOT attempt to reintroduce Region B.
❌ DO NOT perform memory reconnaissance on every board.
❌ DO NOT recompile or rebuild the production firmware during acquisition.
❌ DO NOT run legacy tools (build_firmware.py, check_linker_gate.py, run_experiment.py).
❌ DO NOT edit or rename raw A.bin / C.bin files.
❌ DO NOT start acquisition on any board that failed preflight qualification.
❌ DO NOT manually alter device IDs in device_registry.json.
```

---

## 21. Exact Copy-Paste Command Reference

### Daily Workflow for Every New Board:
```powershell
# 1. Activate Python virtual environment & enter software directory:
.\.venv\Scripts\Activate.ps1
cd ESP32_PUF_Experiment_Software

# 2. Flash frozen v2.3 firmware (SHA-256 verified, no compilation):
python tools\flash_v23.py --port COM3

# 3. Run single-command preflight qualification gate:
python -m acquisition.device_preflight --port COM3

# 4. (If Preflight PASS) Run full 1,000-reading deep-sleep acquisition campaign:
python -m acquisition.acquire_deep_sleep --port COM3 --count 1000
```

---

## 22. Board Completion Criteria

A board is certified **COMPLETE** when:
1. Approved v2.3 firmware flashed with SHA-256 hash match (`[PASS]`).
2. `device_preflight.py` passed all 5 stages (`DEVICE PREFLIGHT PASSED`).
3. `acquire_deep_sleep.py` finished 1,000 valid readings (`DEEP-SLEEP ACQUISITION COMPLETE`).
4. Directory `data_v2/device_XX/deep_sleep/` contains `reading_0001` through `reading_1000`, each containing valid `A.bin` (81,920 B), `C.bin` (16,384 B), and `metadata.json`.

---

## 23. Summary for Teammates (10-Line Quick Start)

```powershell
# 1. Connect new ESP32 via USB and note its COM port (e.g. COM3)
# 2. Activate Python environment from project root:
.\.venv\Scripts\Activate.ps1
# 3. Enter software folder:
cd ESP32_PUF_Experiment_Software
# 4. Flash frozen v2.3 firmware:
python tools\flash_v23.py --port COM3
# 5. Run qualification gate:
python -m acquisition.device_preflight --port COM3
# 6. If PASS, start 1,000-reading acquisition:
python -m acquisition.acquire_deep_sleep --port COM3 --count 1000
# 7. Unplug board when complete and proceed to the next board!
```
