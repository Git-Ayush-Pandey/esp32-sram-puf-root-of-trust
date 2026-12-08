#pragma once

#include <stdint.h>

// -----------------------------------------------------------------------------
// Protocol
// -----------------------------------------------------------------------------
#define PUF_MAGIC 0xAA55DEADUL
#define PUF_PROTOCOL_VERSION 2

// Maximum payload carried by one READ_ALL frame.
#define PUF_CHUNK_SIZE 1024

// -----------------------------------------------------------------------------
// Memory map
// -----------------------------------------------------------------------------
#define PUF_MEMORY_MAP_REVISION "v2.3"

// PUF-A: 80 KiB DRAM
#define PUF_A_START 0x3FFC71F8
#define PUF_A_SIZE  (80 * 1024)
#define PUF_A_END   (PUF_A_START + PUF_A_SIZE)

// PUF-C: 16 KiB DRAM
#define PUF_C_START 0x3FFB9A20
#define PUF_C_SIZE  (16 * 1024)
#define PUF_C_END   (PUF_C_START + PUF_C_SIZE)

// PUF-B was removed in v2.3.

#define PUF_TOTAL_SIZE (PUF_A_SIZE + PUF_C_SIZE)