#pragma once

#include <stdint.h>
#include <stddef.h>

/*
 * ============================================================================
 * ESP32 SRAM-PUF MEMORY CONFIGURATION & PROTOCOL CONSTANTS
 * ============================================================================
 *
 * Validated Memory Reservations:
 *   PUF-A: 0x3FFC71F8 - 0x3FFD71F8 (64 KiB = 65,536 bytes)
 *   PUF-B: 0x4008F674 - 0x4009F674 (64 KiB = 65,536 bytes)
 *   PUF-C: 0x3FFB9A20 - 0x3FFBDA20 (16 KiB = 16,384 bytes)
 *
 * Total Reserved Space: 144 KiB = 147,456 bytes (1,179,648 bits)
 *
 * IMPORTANT:
 *   Do NOT modify these addresses or sizes during data collection.
 *   These regions are reserved via SOC_RESERVE_MEMORY_REGION() in
 *   puf_reservations.cpp to prevent the heap allocator from touching them.
 * ============================================================================
 */

#define PUF_FIRMWARE_VERSION "2.0.0"
#define PUF_EXPERIMENT_NAME  "ESP32_SRAM_PUF_STUDY"

/* PUF-A definitions */
#define PUF_A_START       0x3FFC71F8UL
#define PUF_A_SIZE        65536UL          /* 64 KiB */
#define PUF_A_END         (PUF_A_START + PUF_A_SIZE)

/* PUF-B definitions */
#define PUF_B_START       0x4008F674UL
#define PUF_B_SIZE        65536UL          /* 64 KiB */
#define PUF_B_END         (PUF_B_START + PUF_B_SIZE)

/* PUF-C definitions */
#define PUF_C_START       0x3FFB9A20UL
#define PUF_C_SIZE        16384UL          /* 16 KiB */
#define PUF_C_END         (PUF_C_START + PUF_C_SIZE)

/* Total combined size */
#define PUF_TOTAL_SIZE    (PUF_A_SIZE + PUF_B_SIZE + PUF_C_SIZE) /* 147,456 bytes */

/* Binary Transfer Framing Protocol */
#define PUF_SYNC_WORD_0   0xAA
#define PUF_SYNC_WORD_1   0x55
#define PUF_SYNC_WORD_2   0xDE
#define PUF_SYNC_WORD_3   0xAD

#define PUF_CHUNK_SIZE    1024UL           /* Transmit in 1024-byte framed chunks */

/* Region identifiers in protocol packets */
#define PUF_REGION_ID_A   0x0A
#define PUF_REGION_ID_B   0x0B
#define PUF_REGION_ID_C   0x0C

/* Packet Types */
#define PKT_TYPE_HEADER   0x01
#define PKT_TYPE_DATA     0x02
#define PKT_TYPE_FOOTER   0x03

#pragma pack(push, 1)
struct PufPacketHeader {
    uint8_t  sync[4];        /* 0xAA, 0x55, 0xDE, 0xAD */
    uint8_t  pkt_type;       /* PKT_TYPE_* */
    uint8_t  region_id;      /* PUF_REGION_ID_* */
    uint16_t chunk_index;    /* 0-indexed */
    uint16_t total_chunks;   /* Total chunks for this region */
    uint16_t payload_len;    /* Number of data bytes in payload */
};

struct PufStreamSummary {
    uint32_t total_bytes;
    uint32_t crc32_total;
    uint32_t duration_us;
};
#pragma pack(pop)
