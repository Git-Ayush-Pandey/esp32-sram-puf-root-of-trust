#include "heap_memory_layout.h"
/*
 * Combination reservation
 *
 * SRAM-A = 64 KiB
 * SRAM-B = 64 KiB
 * SRAM-C = 16 KiB
 */
/* SRAM-A */
SOC_RESERVE_MEMORY_REGION(
    0x3FFC71F8,
    0x3FFD71F8,
    puf_a
);
/* SRAM-B */
SOC_RESERVE_MEMORY_REGION(
    0x4008F674,
    0x4009F674,
    puf_b
);
/* SRAM-C */
SOC_RESERVE_MEMORY_REGION(
    0x3FFB9A20,
    0x3FFBDA20,
    puf_c
);
