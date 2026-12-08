#include "pairing_state.h"
#include <string.h>

static char s_pending_host_key_id[BTP3_MAX_ID_LEN];
static int s_pair_pending = 0;

int btp3_host_registry_upsert(const char *host_key_id, const uint8_t host_pub65[65]);
int btp3_host_registry_remove(const char *host_key_id);
void btp3_host_registry_reset(void);
void btp3_idp_registry_reset(void);

void btp3_pairing_init(void) {
    s_pair_pending = 0;
    memset(s_pending_host_key_id, 0, sizeof(s_pending_host_key_id));
    btp3_host_registry_reset();
    btp3_idp_registry_reset();
}

int btp3_pairing_begin(const char *host_key_id) {
    if (!host_key_id || !host_key_id[0] || strlen(host_key_id) >= BTP3_MAX_ID_LEN) return -1;
    strncpy(s_pending_host_key_id, host_key_id, BTP3_MAX_ID_LEN - 1);
    s_pending_host_key_id[BTP3_MAX_ID_LEN - 1] = '\0';
    s_pair_pending = 1;
    return 0;
}

int btp3_pairing_commit(const char *host_key_id, const uint8_t host_pub65[65],
                        const uint8_t idp_pub65[65], const char *idp_kid) {
    if (!s_pair_pending) return -1;
    if (!host_key_id || strcmp(s_pending_host_key_id, host_key_id) != 0) return -1;
    if (!host_pub65 || host_pub65[0] != 0x04) return -1;
    /* Pin IDP key before upserting host so commit remains atomic on capacity/validation error */
    if (idp_kid && idp_pub65 && idp_pub65[0] == 0x04) {
        if (btp3_idp_key_pin(idp_kid, idp_pub65) != 0) return -1;
    }
    if (btp3_host_registry_upsert(host_key_id, host_pub65) != 0) return -1;
    s_pair_pending = 0;
    memset(s_pending_host_key_id, 0, sizeof(s_pending_host_key_id));
    return 0;
}

int btp3_pairing_revoke(const char *host_key_id) {
    return btp3_host_registry_remove(host_key_id);
}

int btp3_pairing_is_paired(void) {
    return btp3_host_registry_first_active() != NULL ? 1 : 0;
}
