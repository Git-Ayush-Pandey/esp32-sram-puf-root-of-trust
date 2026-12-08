#pragma once

#define PUF_REGION_A 1
#define PUF_REGION_B 2
#define PUF_REGION_C 3

/*
 * Combination experiment:
 * A = 64 KiB
 * B = 64 KiB
 * C = 16 KiB
 */
#define PUF_TEST_REGION PUF_REGION_A
#define PUF_TEST_SIZE_BYTES 65536UL

#define PUF_A_START 0x3FFC71F8UL
#define PUF_B_START 0x4008F674UL
#define PUF_C_START 0x3FFB9A20UL