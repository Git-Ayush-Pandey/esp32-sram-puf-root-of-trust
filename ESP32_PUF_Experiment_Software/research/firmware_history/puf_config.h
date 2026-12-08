#pragma once
#include <stdint.h>

/*
 * ESP32 SRAM-PUF independent-region experiment.
 *
 * Test ONE region at a time.
 * Change only PUF_TEST_REGION and PUF_TEST_SIZE_BYTES.
 *
 * Current experimentally accepted limit:
 *   SRAM-A = 80 KiB
 */

#define PUF_REGION_A 1
#define PUF_REGION_B 2
#define PUF_REGION_C 3

/* ===== ACTIVE TEST ===== */
#define PUF_TEST_REGION PUF_REGION_A
#define PUF_TEST_SIZE_BYTES 81920UL   /* 80 KiB */

/*
 * Physical candidate starts from the current controlled build.
 */
#define PUF_A_START 0x3FFC71F8UL
#define PUF_B_START 0x4008F674UL
#define PUF_C_START 0x3FFB9A20UL

#if PUF_TEST_REGION == PUF_REGION_A
  #define PUF_ACTIVE_START PUF_A_START
#elif PUF_TEST_REGION == PUF_REGION_B
  #define PUF_ACTIVE_START PUF_B_START
#elif PUF_TEST_REGION == PUF_REGION_C
  #define PUF_ACTIVE_START PUF_C_START
#else
  #error "Invalid PUF_TEST_REGION"
#endif

#define PUF_ACTIVE_END (PUF_ACTIVE_START + PUF_TEST_SIZE_BYTES)

#if PUF_TEST_REGION == PUF_REGION_A
  #define PUF_ACTIVE_NAME "PUF-A"
#elif PUF_TEST_REGION == PUF_REGION_B
  #define PUF_ACTIVE_NAME "PUF-B"
#else
  #define PUF_ACTIVE_NAME "PUF-C"
#endif

static_assert((PUF_TEST_SIZE_BYTES % 4UL) == 0UL,
              "PUF test size must be 4-byte aligned");
