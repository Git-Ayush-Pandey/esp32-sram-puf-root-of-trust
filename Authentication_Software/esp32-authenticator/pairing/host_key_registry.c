#include "pairing_state.h"
#include <string.h>

#ifdef ESP_PLATFORM
#include "nvs.h"
#endif

static btp3_host_slot_t s_hosts[BTP3_MAX_HOSTS];
static btp3_idp_key_slot_t s_idp_keys[BTP3_MAX_IDP_KEYS];

static void persist_hosts_nvs(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_blob(h, "hosts", s_hosts, sizeof(s_hosts));
        nvs_commit(h);
        nvs_close(h);
    }
#endif
}

static void persist_idp_keys_nvs(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_blob(h, "idp_keys", s_idp_keys, sizeof(s_idp_keys));
        nvs_commit(h);
        nvs_close(h);
    }
#endif
}

void btp3_registry_load_persisted(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READONLY, &h) == ESP_OK) {
        size_t sz = sizeof(s_hosts);
        nvs_get_blob(h, "hosts", s_hosts, &sz);
        sz = sizeof(s_idp_keys);
        nvs_get_blob(h, "idp_keys", s_idp_keys, &sz);
        nvs_close(h);
    }
#endif
}

void btp3_host_registry_reset(void) {
    memset(s_hosts, 0, sizeof(s_hosts));
}

void btp3_idp_registry_reset(void) {
    memset(s_idp_keys, 0, sizeof(s_idp_keys));
}

int btp3_host_registry_upsert(const char *host_key_id, const uint8_t host_pub65[65]) {
    if (!host_key_id || !host_key_id[0] || strlen(host_key_id) >= BTP3_MAX_ID_LEN ||
        !host_pub65 || host_pub65[0] != 0x04) return -1;
    int free_idx = -1;
    for (int i = 0; i < BTP3_MAX_HOSTS; i++) {
        if (s_hosts[i].active && strcmp(s_hosts[i].host_key_id, host_key_id) == 0) {
            memcpy(s_hosts[i].host_pub65, host_pub65, 65);
            persist_hosts_nvs();
            return 0;
        }
        if (!s_hosts[i].active && free_idx < 0) free_idx = i;
    }
    if (free_idx < 0) return -1;
    s_hosts[free_idx].active = 1;
    strncpy(s_hosts[free_idx].host_key_id, host_key_id, BTP3_MAX_ID_LEN - 1);
    s_hosts[free_idx].host_key_id[BTP3_MAX_ID_LEN - 1] = '\0';
    memcpy(s_hosts[free_idx].host_pub65, host_pub65, 65);
    persist_hosts_nvs();
    return 0;
}

int btp3_host_registry_remove(const char *host_key_id) {
    if (!host_key_id) return -1;
    for (int i = 0; i < BTP3_MAX_HOSTS; i++) {
        if (s_hosts[i].active && strcmp(s_hosts[i].host_key_id, host_key_id) == 0) {
            memset(&s_hosts[i], 0, sizeof(s_hosts[i]));
            persist_hosts_nvs();
            return 0;
        }
    }
    return -1;
}

const btp3_host_slot_t *btp3_host_registry_find(const char *host_key_id) {
    if (!host_key_id) return NULL;
    for (int i = 0; i < BTP3_MAX_HOSTS; i++) {
        if (s_hosts[i].active && strcmp(s_hosts[i].host_key_id, host_key_id) == 0) {
            return &s_hosts[i];
        }
    }
    return NULL;
}

const btp3_host_slot_t *btp3_host_registry_first_active(void) {
    for (int i = 0; i < BTP3_MAX_HOSTS; i++) {
        if (s_hosts[i].active) return &s_hosts[i];
    }
    return NULL;
}

int btp3_idp_key_pin(const char *kid, const uint8_t idp_pub65[65]) {
    if (!kid || !kid[0] || strlen(kid) >= BTP3_MAX_ID_LEN || !idp_pub65 || idp_pub65[0] != 0x04) {
        return -1;
    }
    int free_idx = -1;
    for (int i = 0; i < BTP3_MAX_IDP_KEYS; i++) {
        if (s_idp_keys[i].active && strcmp(s_idp_keys[i].kid, kid) == 0) {
            memcpy(s_idp_keys[i].idp_pub65, idp_pub65, 65);
            persist_idp_keys_nvs();
            return 0;
        }
        if (!s_idp_keys[i].active && free_idx < 0) free_idx = i;
    }
    if (free_idx < 0) {
        memmove(&s_idp_keys[0], &s_idp_keys[1], (BTP3_MAX_IDP_KEYS - 1) * sizeof(btp3_idp_key_slot_t));
        free_idx = BTP3_MAX_IDP_KEYS - 1;
        memset(&s_idp_keys[free_idx], 0, sizeof(s_idp_keys[free_idx]));
    }
    s_idp_keys[free_idx].active = 1;
    strncpy(s_idp_keys[free_idx].kid, kid, BTP3_MAX_ID_LEN - 1);
    s_idp_keys[free_idx].kid[BTP3_MAX_ID_LEN - 1] = '\0';
    memcpy(s_idp_keys[free_idx].idp_pub65, idp_pub65, 65);
    persist_idp_keys_nvs();
    return 0;
}

const btp3_idp_key_slot_t *btp3_idp_key_find(const char *kid) {
    if (!kid) return NULL;
    for (int i = 0; i < BTP3_MAX_IDP_KEYS; i++) {
        if (s_idp_keys[i].active && strcmp(s_idp_keys[i].kid, kid) == 0) {
            return &s_idp_keys[i];
        }
    }
    return NULL;
}

const btp3_idp_key_slot_t *btp3_idp_registry_first_active(void) {
    for (int i = 0; i < BTP3_MAX_IDP_KEYS; i++) {
        if (s_idp_keys[i].active) return &s_idp_keys[i];
    }
    return NULL;
}
