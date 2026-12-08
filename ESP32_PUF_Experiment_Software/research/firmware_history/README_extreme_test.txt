ESP32 SRAM-PUF EXTREME REGION BASELINE
======================================

Current conclusion:
  SRAM-A = 80 KiB accepted
  SRAM-A = 96 KiB rejected
  SRAM-B = 64 KiB accepted
  SRAM-C = 16 KiB accepted

This package tests ONE region at a time.

FILES
-----
puf_config.h
  Single source of truth for active region and active size.

firmware/heap_carveout_audit/heap_carveout_audit.ino
  Runtime heap/available-memory audit.

firmware/heap_carveout_audit/puf_reservation_test.cpp
  Runtime heap reservation using the same configuration.

firmware/heap_carveout_audit/puf_sram.ld
  Existing 16 KiB linker baseline.

platform.local.txt
  Forces puf_sram.ld into the final link.

CURRENT CONFIG
--------------
PUF_TEST_REGION     = PUF_REGION_A
PUF_TEST_SIZE_BYTES = 81920UL

That means:
  PUF-A = 80 KiB

A EXTREME SEARCH
----------------
80 KiB is currently treated as the accepted A limit.

Do not change A further unless you want a boundary-refinement
experiment such as 81, 82, 84, 88 KiB.

B SEARCH
--------
Known accepted:
  64 KiB = 65536 bytes

Current candidate upper end:
  0x4008F674 -> 0x400A0000
  about 66.39 KiB

Start with:
  #define PUF_TEST_REGION PUF_REGION_B
  #define PUF_TEST_SIZE_BYTES 65536UL

Then try:
  66048UL  (64.5 KiB)
  66560UL  (65.0 KiB)
  67072UL  (65.5 KiB)
  67584UL  (66.0 KiB)
  67968UL  (66.375 KiB)

Use 4-byte aligned values.

C SEARCH
--------
Known accepted:
  16 KiB = 16384 bytes

Current candidate upper extent:
  0x3FFB9A20 -> 0x3FFBDB28
  16648 bytes

Try:
  16384UL
  16400UL
  16500UL
  16600UL
  16640UL

Then refine around the last passing value.

PASS CRITERIA
-------------
A candidate is accepted only when:

1. The ESP32 boots normally.
2. ACTIVE EXTREME TEST says:
     PASS - NOT HEAP ACCESSIBLE
3. ACTIVE RESERVATION PRESENCE CHECK says:
     PASS - absent from available memory
4. MALLOC RESULT says:
     PASS - NO PUF OVERLAP
5. No reset loop or boot-time assertion occurs.

IMPORTANT
---------
Only change PUF_TEST_REGION or PUF_TEST_SIZE_BYTES between trials.
Do not change the sketch structure, globals, libraries, compiler,
or unrelated linker inputs during the boundary search.

The linker-defined .puf_sram section remains a separate 16 KiB
baseline. It is not included in the A/B/C extreme-region size.

After A/B/C maxima are established, calculate combinations that
sum to 192 KiB.
