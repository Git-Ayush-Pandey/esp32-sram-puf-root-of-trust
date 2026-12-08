#include "puf.h"
#include "../crypto/crypto.h"
#include <string.h>

#ifdef ESP_PLATFORM
/*
 * ESP32 hardware startup SRAM capture.
 * Reserved .noinit region is NOT zeroed by startup code before app_main.
 * A constructor attribute runs prior to app_main, or call btp3_puf_early_capture_init()
 * from a custom call_start_cpu0 hook for production BTP2-validated capture.
 */
__attribute__((section(".noinit"))) static uint8_t s_btp2_reserved_sram[2048];
static uint8_t s_captured_sram[BTP3_PUF_SRAM_BYTES];
static int s_captured_valid = 0;

__attribute__((constructor, used)) void btp3_puf_early_capture_init(void) {
    if (s_captured_valid) return;
    size_t count = 0;
    const uint16_t *offsets = btp3_puf_get_selected_offsets(&count);
    for (size_t i = 0; i < count && i < BTP3_PUF_SRAM_BYTES; i++) {
        s_captured_sram[i] = s_btp2_reserved_sram[offsets[i]];
    }
    s_captured_valid = 1;
}

int btp3_puf_capture_selected_sram(uint8_t out_sram[BTP3_PUF_SRAM_BYTES]) {
    if (!s_captured_valid) {
        btp3_puf_early_capture_init();
    }
    memcpy(out_sram, s_captured_sram, BTP3_PUF_SRAM_BYTES);
    return 0;
}
#else
/* Host simulation SRAM buffer + noise mask (for testing bit-error tolerance) */
static uint8_t s_sim_sram[BTP3_PUF_SRAM_BYTES];
static uint8_t s_sim_noise[BTP3_PUF_SRAM_BYTES];
static int s_sim_initialized = 0;

void btp3_puf_early_capture_init(void) {
    if (!s_sim_initialized) {
        /* Deterministic pseudo-random nominal SRAM pattern for unconfigured sim */
        uint32_t x = 0x9E3779B9u;
        for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            s_sim_sram[i] = (uint8_t)(x & 0xFFu);
        }
        memset(s_sim_noise, 0, sizeof(s_sim_noise));
        s_sim_initialized = 1;
    }
}

void btp3_puf_sim_set_reference_sram(const uint8_t sram[BTP3_PUF_SRAM_BYTES]) {
    memcpy(s_sim_sram, sram, BTP3_PUF_SRAM_BYTES);
    s_sim_initialized = 1;
}

void btp3_puf_sim_set_noise_mask(const uint8_t mask[BTP3_PUF_SRAM_BYTES]) {
    memcpy(s_sim_noise, mask, BTP3_PUF_SRAM_BYTES);
}

int btp3_puf_capture_selected_sram(uint8_t out_sram[BTP3_PUF_SRAM_BYTES]) {
    if (!s_sim_initialized) btp3_puf_early_capture_init();
    for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
        out_sram[i] = s_sim_sram[i] ^ s_sim_noise[i];
    }
    return 0;
}
#endif
