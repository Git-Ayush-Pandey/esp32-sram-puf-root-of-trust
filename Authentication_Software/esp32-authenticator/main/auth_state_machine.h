#ifndef BTP3_AUTH_STATE_MACHINE_H
#define BTP3_AUTH_STATE_MACHINE_H

#include "../protocol/serial_frame.h"
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void btp3_auth_init(const char *credential_id);
void btp3_auth_load_persisted(void);

int btp3_auth_handle_frame(const btp3_serial_frame_t *req,
                           uint8_t *resp_buf, size_t resp_cap, size_t *resp_len);

const char *btp3_auth_get_credential_id(void);
uint32_t btp3_auth_get_counter(void);
void btp3_auth_set_counter(uint32_t counter);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_AUTH_STATE_MACHINE_H */
