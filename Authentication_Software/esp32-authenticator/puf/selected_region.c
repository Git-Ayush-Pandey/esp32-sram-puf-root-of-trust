#include "puf.h"
#include <string.h>

/*
 * BTP2-selected SRAM region mapping.
 * In hardware deployment on ESP32-D0WDQ6, this maps to the validated DRAM0/RTC
 * addresses reserved in the linker script so startup initialization does not
 * clobber the power-up state before btp3_puf_early_capture_init() executes.
 */
static uint16_t s_selected_offsets[BTP3_PUF_SRAM_BYTES];
static int s_offsets_init = 0;

const uint16_t *btp3_puf_get_selected_offsets(size_t *count_out) {
    if (!s_offsets_init) {
        /* Deterministic stride selection across a 2 KiB reserved SRAM window */
        for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
            s_selected_offsets[i] = (uint16_t)((i * 7u) % 2048u);
        }
        s_offsets_init = 1;
    }
    if (count_out) *count_out = BTP3_PUF_SRAM_BYTES;
    return s_selected_offsets;
}
