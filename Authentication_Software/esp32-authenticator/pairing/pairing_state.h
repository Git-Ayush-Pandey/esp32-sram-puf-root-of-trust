#ifndef BTP3_PAIRING_STATE_H
#define BTP3_PAIRING_STATE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BTP3_MAX_HOSTS 4
#define BTP3_MAX_IDP_KEYS 4
#define BTP3_MAX_ID_LEN 64

typedef struct {
    int active;
    char host_key_id[BTP3_MAX_ID_LEN];
    uint8_t host_pub65[65];
} btp3_host_slot_t;

typedef struct {
    int active;
    char kid[BTP3_MAX_ID_LEN];
    uint8_t idp_pub65[65];
} btp3_idp_key_slot_t;

void btp3_pairing_init(void);
int btp3_pairing_begin(const char *host_key_id);
int btp3_pairing_commit(const char *host_key_id, const uint8_t host_pub65[65],
                        const uint8_t idp_pub65[65], const char *idp_kid);
int btp3_pairing_revoke(const char *host_key_id);
int btp3_pairing_is_paired(void);
const btp3_host_slot_t *btp3_host_registry_find(const char *host_key_id);
const btp3_host_slot_t *btp3_host_registry_first_active(void);

int btp3_idp_key_pin(const char *kid, const uint8_t idp_pub65[65]);
const btp3_idp_key_slot_t *btp3_idp_key_find(const char *kid);
const btp3_idp_key_slot_t *btp3_idp_registry_first_active(void);

void btp3_registry_load_persisted(void);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_PAIRING_STATE_H */
