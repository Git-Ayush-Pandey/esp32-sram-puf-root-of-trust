#ifndef BTP3_PUF_H
#define BTP3_PUF_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BTP3_PUF_SECRET_BYTES 32u
#define BTP3_PUF_NIBBLES      64u
#define BTP3_PUF_HAMMING_BITS 7u
#define BTP3_PUF_REP_FACTOR   5u
#define BTP3_PUF_SRAM_BYTES   280u /* (64 * 7 * 5) / 8 */

/* Must be called at earliest startup before runtime .bss/.data init overwrites SRAM. */
void btp3_puf_early_capture_init(void);

/* Capture BTP3_PUF_SRAM_BYTES of selected SRAM cells into out_sram. */
int btp3_puf_capture_selected_sram(uint8_t out_sram[BTP3_PUF_SRAM_BYTES]);

/* Selected region / cell offset table from BTP2 characterization. */
const uint16_t *btp3_puf_get_selected_offsets(size_t *count_out);

/* Helper data storage + CRC32 integrity verification. */
typedef struct {
    uint8_t version;
    uint32_t key_version;
    uint8_t helper_data[BTP3_PUF_SRAM_BYTES];
    uint32_t helper_crc32;
    uint8_t expected_device_pub65[65];
    uint8_t valid;
} btp3_puf_helper_record_t;

int btp3_helper_data_load(btp3_puf_helper_record_t *rec);
int btp3_helper_data_store(const btp3_puf_helper_record_t *rec);
int btp3_helper_data_verify_crc(const btp3_puf_helper_record_t *rec);

/* Fuzzy extractor Gen / Rep + domain-separated HKDF-SHA256 key derivation. */
int btp3_puf_enroll(const uint8_t sram_ref[BTP3_PUF_SRAM_BYTES],
                    const uint8_t secret32[BTP3_PUF_SECRET_BYTES],
                    const uint8_t *device_ctx, size_t ctx_len,
                    uint32_t key_version,
                    btp3_puf_helper_record_t *out_rec);

int btp3_puf_reconstruct_scalar(const uint8_t sram_noisy[BTP3_PUF_SRAM_BYTES],
                                const btp3_puf_helper_record_t *rec,
                                const uint8_t *device_ctx, size_t ctx_len,
                                uint8_t out_scalar32[32]);

#ifndef ESP_PLATFORM
/* Host-only simulation hooks for testing bit-flip noise & enrollment */
void btp3_puf_sim_set_reference_sram(const uint8_t sram[BTP3_PUF_SRAM_BYTES]);
void btp3_puf_sim_set_noise_mask(const uint8_t mask[BTP3_PUF_SRAM_BYTES]);
#endif

#ifdef __cplusplus
}
#endif

#endif /* BTP3_PUF_H */
