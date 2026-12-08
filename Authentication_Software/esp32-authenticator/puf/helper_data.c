#include "puf.h"
#include "../protocol/serial_frame.h"
#include <string.h>

#ifdef ESP_PLATFORM
#include "nvs.h"
#include "nvs_flash.h"
#endif

static btp3_puf_helper_record_t s_helper_store;

int btp3_helper_data_verify_crc(const btp3_puf_helper_record_t *rec) {
    if (!rec || !rec->valid) return 0;
    uint32_t actual = btp3_crc32(rec->helper_data, BTP3_PUF_SRAM_BYTES);
    return actual == rec->helper_crc32 ? 1 : 0;
}

int btp3_helper_data_store(const btp3_puf_helper_record_t *rec) {
    if (!rec) return -1;
    memcpy(&s_helper_store, rec, sizeof(s_helper_store));
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READWRITE, &h) == ESP_OK) {
        esp_err_t err = nvs_set_blob(h, "helper_rec", &s_helper_store, sizeof(s_helper_store));
        if (err == ESP_OK) {
            err = nvs_commit(h);
        }
        nvs_close(h);
        if (err != ESP_OK) return -1;
    }
#endif
    return 0;
}

int btp3_helper_data_load(btp3_puf_helper_record_t *rec) {
    if (!rec) return -1;
#ifdef ESP_PLATFORM
    if (!s_helper_store.valid) {
        nvs_handle_t h;
        if (nvs_open("btp3", NVS_READONLY, &h) == ESP_OK) {
            size_t sz = sizeof(s_helper_store);
            btp3_puf_helper_record_t tmp;
            if (nvs_get_blob(h, "helper_rec", &tmp, &sz) == ESP_OK &&
                sz == sizeof(tmp) &&
                btp3_helper_data_verify_crc(&tmp)) {
                memcpy(&s_helper_store, &tmp, sizeof(tmp));
            }
            nvs_close(h);
        }
    }
#endif
    if (!s_helper_store.valid) return -1;
    if (!btp3_helper_data_verify_crc(&s_helper_store)) return -1;
    memcpy(rec, &s_helper_store, sizeof(*rec));
    return 0;
}
