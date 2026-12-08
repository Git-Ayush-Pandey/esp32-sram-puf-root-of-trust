#include "message_schema.h"
#include "cbor_min.h"
#include <string.h>

int btp3_parse_challenge_cbor(const uint8_t *buf, size_t len, btp3_challenge_t *out) {
    if (!buf || !out) return -1;
    memset(out, 0, sizeof(*out));
    btp3_cbor_reader_t r;
    btp3_cbor_reader_init(&r, buf, len);
    size_t count = 0;
    if (btp3_cbor_read_map_header(&r, &count) != 0 || count != 11u) return -1;

    for (size_t i = 0; i < count; i++) {
        uint64_t key = 0;
        if (btp3_cbor_read_uint(&r, &key) != 0 || key != (uint64_t)(i + 1u)) return -1;
        switch (key) {
            case 1:
                if (btp3_cbor_read_uint(&r, &out->protocol_version) != 0) return -1;
                break;
            case 2:
                if (btp3_cbor_read_text(&r, out->message_type, sizeof(out->message_type)) != 0) return -1;
                break;
            case 3:
                if (btp3_cbor_read_text(&r, out->credential_id, sizeof(out->credential_id)) != 0) return -1;
                break;
            case 4:
                if (btp3_cbor_read_text(&r, out->transaction_id, sizeof(out->transaction_id)) != 0) return -1;
                break;
            case 5: {
                const uint8_t *nptr = NULL;
                size_t nlen = 0;
                if (btp3_cbor_read_bytes(&r, &nptr, &nlen) != 0 || nlen != 32u) return -1;
                memcpy(out->nonce, nptr, 32u);
                break;
            }
            case 6:
                if (btp3_cbor_read_text(&r, out->issuer, sizeof(out->issuer)) != 0) return -1;
                break;
            case 7:
                if (btp3_cbor_read_text(&r, out->rp_client_id, sizeof(out->rp_client_id)) != 0) return -1;
                break;
            case 8:
                if (btp3_cbor_read_uint(&r, &out->issued_at) != 0) return -1;
                break;
            case 9:
                if (btp3_cbor_read_uint(&r, &out->expires_at) != 0) return -1;
                break;
            case 10:
                if (btp3_cbor_read_text(&r, out->host_key_id, sizeof(out->host_key_id)) != 0) return -1;
                break;
            case 11:
                if (btp3_cbor_read_text(&r, out->idp_signing_kid, sizeof(out->idp_signing_kid)) != 0) return -1;
                break;
            default:
                return -1;
        }
    }
    if (r.pos != r.len) return -1;
    if (out->protocol_version != 1u || strcmp(out->message_type, "AUTH_CHALLENGE") != 0) return -1;
    return 0;
}

int btp3_parse_auth_request_cbor(const uint8_t *buf, size_t len, btp3_auth_request_t *out) {
    if (!buf || !out) return -1;
    memset(out, 0, sizeof(*out));
    btp3_cbor_reader_t r;
    btp3_cbor_reader_init(&r, buf, len);
    size_t count = 0;
    if (btp3_cbor_read_map_header(&r, &count) != 0 || count != 8u) return -1;

    for (size_t i = 0; i < count; i++) {
        uint64_t key = 0;
        if (btp3_cbor_read_uint(&r, &key) != 0 || key != (uint64_t)(i + 1u)) return -1;
        switch (key) {
            case 1:
                if (btp3_cbor_read_uint(&r, &out->protocol_version) != 0) return -1;
                break;
            case 2:
                if (btp3_cbor_read_text(&r, out->credential_id, sizeof(out->credential_id)) != 0) return -1;
                break;
            case 3:
                if (btp3_cbor_read_text(&r, out->transaction_id, sizeof(out->transaction_id)) != 0) return -1;
                break;
            case 4:
                if (btp3_cbor_read_bytes(&r, &out->challenge_bytes, &out->challenge_len) != 0) return -1;
                break;
            case 5: {
                const uint8_t *sig = NULL;
                size_t slen = 0;
                if (btp3_cbor_read_bytes(&r, &sig, &slen) != 0 || slen != 64u) return -1;
                memcpy(out->idp_signature, sig, 64u);
                break;
            }
            case 6:
                if (btp3_cbor_read_text(&r, out->idp_signing_kid, sizeof(out->idp_signing_kid)) != 0) return -1;
                break;
            case 7:
                if (btp3_cbor_read_text(&r, out->host_key_id, sizeof(out->host_key_id)) != 0) return -1;
                break;
            case 8: {
                const uint8_t *sig = NULL;
                size_t slen = 0;
                if (btp3_cbor_read_bytes(&r, &sig, &slen) != 0 || slen != 64u) return -1;
                memcpy(out->host_signature, sig, 64u);
                break;
            }
            default:
                return -1;
        }
    }
    if (r.pos != r.len) return -1;
    if (out->protocol_version != 1u) return -1;
    return 0;
}
