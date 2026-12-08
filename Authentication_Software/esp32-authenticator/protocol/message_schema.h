#ifndef BTP3_MESSAGE_SCHEMA_H
#define BTP3_MESSAGE_SCHEMA_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint64_t protocol_version;
    char message_type[32];
    char credential_id[64];
    char transaction_id[64];
    uint8_t nonce[32];
    char issuer[128];
    char rp_client_id[64];
    uint64_t issued_at;
    uint64_t expires_at;
    char host_key_id[64];
    char idp_signing_kid[64];
} btp3_challenge_t;

typedef struct {
    uint64_t protocol_version;
    char credential_id[64];
    char transaction_id[64];
    const uint8_t *challenge_bytes;
    size_t challenge_len;
    uint8_t idp_signature[64];
    char idp_signing_kid[64];
    char host_key_id[64];
    uint8_t host_signature[64];
} btp3_auth_request_t;

int btp3_parse_challenge_cbor(const uint8_t *buf, size_t len, btp3_challenge_t *out);
int btp3_parse_auth_request_cbor(const uint8_t *buf, size_t len, btp3_auth_request_t *out);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_MESSAGE_SCHEMA_H */
