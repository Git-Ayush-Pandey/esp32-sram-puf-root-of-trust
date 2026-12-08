#include "heap_memory_layout.h"

/*
 * ============================================================================
 * ESP32 SRAM-PUF MEMORY RESERVATIONS
 *
 * This file reserves the three validated continuous memory blocks from the
 * ESP-IDF heap allocator. When compiled into the project, the heap allocator
 * completely skips these regions, ensuring that no dynamic memory allocations,
 * stacks, or system buffers are placed within them.
 *
 * Reserved Regions:
 *   SRAM-A: 0x3FFC71F8 to 0x3FFD71F8 (64 KiB)
 *   SRAM-B: 0x4008F674 to 0x4009F674 (64 KiB)
 *   SRAM-C: 0x3FFB9A20 to 0x3FFBDA20 (16 KiB)
 *
 * Total: 144 KiB (147,456 bytes)
 * ============================================================================
 */

/* SRAM-A: 64 KiB */
SOC_RESERVE_MEMORY_REGION(
    0x3FFC71F8,
    0x3FFD71F8,
    puf_a
);

/* SRAM-B: 64 KiB */
SOC_RESERVE_MEMORY_REGION(
    0x4008F674,
    0x4009F674,
    puf_b
);

/* SRAM-C: 16 KiB */
SOC_RESERVE_MEMORY_REGION(
    0x3FFB9A20,
    0x3FFBDA20,
    puf_c
);
