# End-to-End ESP32 SRAM-PUF Pipeline Report (`device_02` / `PUF-A`)

- **Status:** `PASS`
- **Mode:** `offline`
- **Duration:** `83.17s`

## Extracted 8 KiB Window & 2 KiB PUF
- **8 KiB Contiguous SRAM Window:** `0x3FFD3FCC` – `0x3FFD5FCC`
- **100%-Stable Pool Inside Window:** `38,557 / 65,536` bits
- **Selected PUF Size:** `16,384` bits (`2,048` bytes / `2 KiB`)
- **Selected Majority 1-Balance:** `50.0061%`
- **Raw-Data Cross-Check:** `3,500` readings verified with `0` flips (`0.0000%` Intra-HD)

## Stored Outputs
- **Per-Bit Hex Addresses (CSV):** `C:\Users\ayush\Imp Docs\Networking\BTP\BTP-3 Latest\results\Device02_Temperature_PUF_Analysis\PUF_A\puf_2kb_selected_addresses.csv`
- **Window Summary (JSON):** `C:\Users\ayush\Imp Docs\Networking\BTP\BTP-3 Latest\results\Device02_Temperature_PUF_Analysis\PUF_A\optimal_8kb_window.json`
- **Firmware C Mask Header (.h):** `C:\Users\ayush\Imp Docs\Networking\BTP\BTP-3 Latest\ESP32_PUF_Experiment_Software\firmware_reference\puf_mask_output\puf_2kb_mask.h`
- **ESP32 Flash Binary Blob (.bin):** `C:\Users\ayush\Imp Docs\Networking\BTP\BTP-3 Latest\results\Device02_Temperature_PUF_Analysis\PUF_A\esp32_provisioning\puf_2kb_mask.bin` (`8,224` bytes, CRC32 verified)
