#include "auth_state_machine.h"
#include "firmware_config.h"
#include "../crypto/crypto.h"
#include "../crypto/p256_portable.h"
#include "../pairing/pairing_state.h"
#include "../protocol/cbor_min.h"
#include "../protocol/message_schema.h"
#include "../puf/puf.h"
#include <stdio.h>
#include <string.h>

#ifdef ESP_PLATFORM
#include "esp_random.h"
#include "nvs.h"
#endif

static char s_credential_id[64];
static uint32_t s_monotonic_counter = 0;
static uint8_t s_seen_nonces[BTP3_NONCE_CACHE_SIZE][32];
static size_t s_nonce_head = 0;
static size_t s_nonce_count = 0;

static void hw_fill_random(uint8_t *buf, size_t len) {
#ifdef ESP_PLATFORM
    esp_fill_random(buf, len);
#else
    FILE *fp = fopen("/dev/urandom", "rb");
    if (fp) {
        size_t got = fread(buf, 1, len, fp);
        fclose(fp);
        if (got == len) return;
    }
    for (size_t i = 0; i < len; i++) {
        buf[i] = (uint8_t)(0xA5u ^ (i * 29u));
    }
#endif
}

static void hw_persist_cred_and_counter(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_str(h, "cred_id", s_credential_id);
        nvs_set_u32(h, "counter", s_monotonic_counter);
        nvs_commit(h);
        nvs_close(h);
    }
#endif
}

static void hw_persist_counter(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_u32(h, "counter", s_monotonic_counter);
        nvs_commit(h);
        nvs_close(h);
    }
#endif
}

void btp3_auth_load_persisted(void) {
#ifdef ESP_PLATFORM
    nvs_handle_t h;
    if (nvs_open("btp3", NVS_READONLY, &h) == ESP_OK) {
        size_t clen = sizeof(s_credential_id);
        if (nvs_get_str(h, "cred_id", s_credential_id, &clen) != ESP_OK || !s_credential_id[0]) {
            strncpy(s_credential_id, "cred_esp32_unprovisioned", sizeof(s_credential_id) - 1);
            s_credential_id[sizeof(s_credential_id) - 1] = '\0';
        }
        uint32_t ctr = 0;
        if (nvs_get_u32(h, "counter", &ctr) == ESP_OK) {
            s_monotonic_counter = ctr;
        }
        nvs_close(h);
    }
    btp3_puf_helper_record_t helper;
    (void)btp3_helper_data_load(&helper);
    btp3_registry_load_persisted();
#endif
}

static int nonce_already_seen(const uint8_t nonce[32]) {
    for (size_t i = 0; i < s_nonce_count; i++) {
        if (memcmp(s_seen_nonces[i], nonce, 32) == 0) return 1;
    }
    return 0;
}

static void record_seen_nonce(const uint8_t nonce[32]) {
    memcpy(s_seen_nonces[s_nonce_head], nonce, 32);
    s_nonce_head = (s_nonce_head + 1u) % BTP3_NONCE_CACHE_SIZE;
    if (s_nonce_count < BTP3_NONCE_CACHE_SIZE) s_nonce_count++;
}

void btp3_auth_init(const char *credential_id) {
    memset(s_credential_id, 0, sizeof(s_credential_id));
    if (credential_id) {
        strncpy(s_credential_id, credential_id, sizeof(s_credential_id) - 1);
    }
    s_monotonic_counter = 0;
    s_nonce_head = 0;
    s_nonce_count = 0;
    memset(s_seen_nonces, 0, sizeof(s_seen_nonces));
    btp3_pairing_init();
}

const char *btp3_auth_get_credential_id(void) {
    return s_credential_id;
}

uint32_t btp3_auth_get_counter(void) {
    return s_monotonic_counter;
}

void btp3_auth_set_counter(uint32_t counter) {
    s_monotonic_counter = counter;
}

static int send_error_frame(uint32_t req_id, const char *code, const char *msg,
                            uint8_t *resp_buf, size_t resp_cap, size_t *resp_len) {
    uint8_t p[256];
    btp3_cbor_writer_t w;
    btp3_cbor_writer_init(&w, p, sizeof(p));
    if (btp3_cbor_write_map_header(&w, 2) != 0) return -1;
    if (btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_text(&w, code) != 0) return -1;
    if (btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_text(&w, msg) != 0) return -1;
    return btp3_encode_frame(BTP3_MSG_ERROR_RESP, req_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
}

int btp3_auth_handle_frame(const btp3_serial_frame_t *req,
                           uint8_t *resp_buf, size_t resp_cap, size_t *resp_len) {
    if (!req || !resp_buf || !resp_len) return -1;
    uint8_t p[512];
    btp3_cbor_writer_t w;
    btp3_cbor_writer_init(&w, p, sizeof(p));

    switch (req->msg_type) {
        case BTP3_MSG_GET_INFO_REQ: {
            if (btp3_cbor_write_map_header(&w, 3) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_uint(&w, BTP3_PROTOCOL_VERSION) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_text(&w, BTP3_FIRMWARE_VERSION) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 3) != 0 || btp3_cbor_write_text(&w, BTP3_CHIP_MODEL) != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_GET_INFO_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_DISCOVER_REQ: {
            if (btp3_cbor_write_map_header(&w, 4) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_text(&w, s_credential_id) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_uint(&w, BTP3_PROTOCOL_VERSION) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 3) != 0 || btp3_cbor_write_text(&w, BTP3_FIRMWARE_VERSION) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 4) != 0 || btp3_cbor_write_array_header(&w, 2) != 0) return -1;
            if (btp3_cbor_write_text(&w, "challenge-response") != 0) return -1;
            if (btp3_cbor_write_text(&w, "host-pairing") != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_DISCOVER_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_GET_STATUS_REQ: {
            const btp3_host_slot_t *slot = btp3_host_registry_first_active();
            if (btp3_cbor_write_map_header(&w, 3) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_bool(&w, slot != NULL) != 0) return -1;
            if (btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_text(&w, slot ? slot->host_key_id : "") != 0) return -1;
            if (btp3_cbor_write_uint(&w, 3) != 0 || btp3_cbor_write_uint(&w, s_monotonic_counter) != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_GET_STATUS_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_PAIR_BEGIN_REQ: {
            btp3_cbor_reader_t r;
            btp3_cbor_reader_init(&r, req->payload, req->payload_len);
            size_t cnt = 0;
            uint64_t k = 0;
            char hkid[64];
            if (btp3_cbor_read_map_header(&r, &cnt) != 0 || cnt != 1 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 1 ||
                btp3_cbor_read_text(&r, hkid, sizeof(hkid)) != 0 ||
                r.pos != r.len ||
                btp3_pairing_begin(hkid) != 0) {
                return send_error_frame(req->request_id, "PAIR_BEGIN_FAILED", "Invalid host_key_id", resp_buf, resp_cap, resp_len);
            }
            if (btp3_cbor_write_map_header(&w, 1) != 0 ||
                btp3_cbor_write_uint(&w, 1) != 0 ||
                btp3_cbor_write_text(&w, "ready") != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_PAIR_BEGIN_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_PAIR_COMMIT_REQ: {
            btp3_cbor_reader_t r;
            btp3_cbor_reader_init(&r, req->payload, req->payload_len);
            size_t cnt = 0;
            if (btp3_cbor_read_map_header(&r, &cnt) != 0 || cnt != 4) {
                return send_error_frame(req->request_id, "PAIR_COMMIT_FAILED", "Invalid map", resp_buf, resp_cap, resp_len);
            }
            char hkid[64], ikid[64];
            const uint8_t *hpub = NULL, *ipub = NULL;
            size_t hlen = 0, ilen = 0;
            uint64_t k = 0;
            if (btp3_cbor_read_uint(&r, &k) != 0 || k != 1 || btp3_cbor_read_text(&r, hkid, sizeof(hkid)) != 0 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 2 || btp3_cbor_read_bytes(&r, &hpub, &hlen) != 0 || hlen != 65 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 3 || btp3_cbor_read_bytes(&r, &ipub, &ilen) != 0 || ilen != 65 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 4 || btp3_cbor_read_text(&r, ikid, sizeof(ikid)) != 0 ||
                r.pos != r.len) {
                return send_error_frame(req->request_id, "PAIR_COMMIT_FAILED", "Malformed fields", resp_buf, resp_cap, resp_len);
            }
            if (btp3_pairing_commit(hkid, hpub, ipub, ikid) != 0) {
                return send_error_frame(req->request_id, "PAIR_COMMIT_FAILED", "Pairing commit rejected", resp_buf, resp_cap, resp_len);
            }
            if (btp3_cbor_write_map_header(&w, 2) != 0 ||
                btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_text(&w, "paired") != 0 ||
                btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_text(&w, hkid) != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_PAIR_COMMIT_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_REVOKE_PAIRING_REQ: {
            btp3_cbor_reader_t r;
            btp3_cbor_reader_init(&r, req->payload, req->payload_len);
            size_t cnt = 0;
            uint64_t k = 0;
            char hkid[64];
            if (btp3_cbor_read_map_header(&r, &cnt) != 0 || cnt != 1 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 1 ||
                btp3_cbor_read_text(&r, hkid, sizeof(hkid)) != 0 ||
                r.pos != r.len ||
                btp3_pairing_revoke(hkid) != 0) {
                return send_error_frame(req->request_id, "REVOKE_FAILED", "Unknown host_key_id", resp_buf, resp_cap, resp_len);
            }
            if (btp3_cbor_write_map_header(&w, 1) != 0 ||
                btp3_cbor_write_uint(&w, 1) != 0 ||
                btp3_cbor_write_text(&w, "revoked") != 0) return -1;
            return btp3_encode_frame(BTP3_MSG_REVOKE_PAIRING_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_AUTH_REQUEST: {
            btp3_auth_request_t ar;
            if (btp3_parse_auth_request_cbor(req->payload, req->payload_len, &ar) != 0) {
                return send_error_frame(req->request_id, "INVALID_AUTH_REQUEST", "Malformed AUTH_REQUEST", resp_buf, resp_cap, resp_len);
            }
            if (strcmp(ar.credential_id, s_credential_id) != 0) {
                return send_error_frame(req->request_id, "CREDENTIAL_MISMATCH", "Credential ID does not match this ESP32", resp_buf, resp_cap, resp_len);
            }

            const btp3_idp_key_slot_t *idp_slot = btp3_idp_key_find(ar.idp_signing_kid);
            if (!idp_slot) {
                return send_error_frame(req->request_id, "UNKNOWN_IDP_KID", "Unrecognized IDP signing key ID", resp_buf, resp_cap, resp_len);
            }
            if (!btp3_verify_idp_signature(idp_slot->idp_pub65, ar.challenge_bytes, ar.challenge_len, ar.idp_signature)) {
                return send_error_frame(req->request_id, "INVALID_IDP_SIG", "IDP challenge signature invalid", resp_buf, resp_cap, resp_len);
            }

            const btp3_host_slot_t *host_slot = btp3_host_registry_find(ar.host_key_id);
            if (!host_slot) {
                return send_error_frame(req->request_id, "UNPAIRED_HOST", "Host key ID is not paired", resp_buf, resp_cap, resp_len);
            }
            if (!btp3_verify_host_signature(host_slot->host_pub65, ar.challenge_bytes, ar.challenge_len, ar.host_signature)) {
                return send_error_frame(req->request_id, "INVALID_HOST_SIG", "Host pairing signature invalid", resp_buf, resp_cap, resp_len);
            }

            btp3_challenge_t ch;
            if (btp3_parse_challenge_cbor(ar.challenge_bytes, ar.challenge_len, &ch) != 0) {
                return send_error_frame(req->request_id, "INVALID_CHALLENGE", "Challenge CBOR validation failed", resp_buf, resp_cap, resp_len);
            }
            if (strcmp(ch.credential_id, s_credential_id) != 0 ||
                strcmp(ch.transaction_id, ar.transaction_id) != 0 ||
                strcmp(ch.host_key_id, ar.host_key_id) != 0 ||
                strcmp(ch.idp_signing_kid, ar.idp_signing_kid) != 0 ||
                ch.expires_at < ch.issued_at) {
                return send_error_frame(req->request_id, "CHALLENGE_BINDING_MISMATCH", "Inner challenge fields mismatch", resp_buf, resp_cap, resp_len);
            }
            if (nonce_already_seen(ch.nonce)) {
                return send_error_frame(req->request_id, "REPLAY_DETECTED", "Nonce already processed", resp_buf, resp_cap, resp_len);
            }
            record_seen_nonce(ch.nonce);

            /* Reconstruct device signing key on demand from SRAM-PUF + Helper Data */
            btp3_puf_helper_record_t helper;
            if (btp3_helper_data_load(&helper) != 0) {
                return send_error_frame(req->request_id, "PUF_NOT_ENROLLED", "Missing or corrupt helper data", resp_buf, resp_cap, resp_len);
            }
            uint8_t sram[BTP3_PUF_SRAM_BYTES];
            uint8_t dev_scalar[32];
            uint8_t dev_sig[64];
            if (btp3_puf_capture_selected_sram(sram) != 0 ||
                btp3_puf_reconstruct_scalar(sram, &helper, (const uint8_t *)s_credential_id, strlen(s_credential_id), dev_scalar) != 0) {
                btp3_secure_zeroize(sram, sizeof(sram));
                btp3_secure_zeroize(dev_scalar, sizeof(dev_scalar));
                return send_error_frame(req->request_id, "PUF_RECONSTRUCT_FAILED", "Failed to reconstruct PUF key", resp_buf, resp_cap, resp_len);
            }
            btp3_secure_zeroize(sram, sizeof(sram));

            int sign_rc = btp3_device_sign_challenge(dev_scalar, ar.challenge_bytes, ar.challenge_len, dev_sig);
            btp3_secure_zeroize(dev_scalar, sizeof(dev_scalar));
            if (sign_rc != 0) {
                return send_error_frame(req->request_id, "DEVICE_SIGN_FAILED", "Signing failed", resp_buf, resp_cap, resp_len);
            }

            s_monotonic_counter++;
            hw_persist_counter();

            if (btp3_cbor_write_map_header(&w, 6) != 0 ||
                btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_uint(&w, BTP3_PROTOCOL_VERSION) != 0 ||
                btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_text(&w, s_credential_id) != 0 ||
                btp3_cbor_write_uint(&w, 3) != 0 || btp3_cbor_write_text(&w, ar.transaction_id) != 0 ||
                btp3_cbor_write_uint(&w, 4) != 0 || btp3_cbor_write_bytes(&w, dev_sig, 64) != 0 ||
                btp3_cbor_write_uint(&w, 5) != 0 || btp3_cbor_write_uint(&w, s_monotonic_counter) != 0 ||
                btp3_cbor_write_uint(&w, 6) != 0 || btp3_cbor_write_text(&w, "OK") != 0) {
                return -1;
            }
            return btp3_encode_frame(BTP3_MSG_AUTH_RESPONSE, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        case BTP3_MSG_ENROLL_REQ: {
            btp3_cbor_reader_t r;
            btp3_cbor_reader_init(&r, req->payload, req->payload_len);
            size_t cnt = 0;
            if (btp3_cbor_read_map_header(&r, &cnt) != 0 || (cnt != 2 && cnt != 3)) {
                return send_error_frame(req->request_id, "ENROLL_FAILED", "Invalid ENROLL_REQ map", resp_buf, resp_cap, resp_len);
            }
            char cred_id[64] = {0};
            char nonce_str[128] = {0};
            int force = 0;
            uint64_t k = 0;
            if (btp3_cbor_read_uint(&r, &k) != 0 || k != 1 || btp3_cbor_read_text(&r, cred_id, sizeof(cred_id)) != 0 ||
                btp3_cbor_read_uint(&r, &k) != 0 || k != 2 || btp3_cbor_read_text(&r, nonce_str, sizeof(nonce_str)) != 0) {
                return send_error_frame(req->request_id, "ENROLL_FAILED", "Malformed ENROLL_REQ fields", resp_buf, resp_cap, resp_len);
            }
            if (cnt == 3) {
                if (btp3_cbor_read_uint(&r, &k) != 0 || k != 3 || btp3_cbor_read_bool(&r, &force) != 0) {
                    return send_error_frame(req->request_id, "ENROLL_FAILED", "Malformed force field", resp_buf, resp_cap, resp_len);
                }
            }
            if (r.pos != r.len || !cred_id[0] || !nonce_str[0]) {
                return send_error_frame(req->request_id, "ENROLL_FAILED", "Empty credential_id or nonce", resp_buf, resp_cap, resp_len);
            }

            btp3_puf_helper_record_t existing;
            if (!force && btp3_helper_data_load(&existing) == 0) {
                return send_error_frame(req->request_id, "ALREADY_ENROLLED", "Device already enrolled", resp_buf, resp_cap, resp_len);
            }

            uint8_t sram[BTP3_PUF_SRAM_BYTES];
            uint8_t secret[BTP3_PUF_SECRET_BYTES];
            if (btp3_puf_capture_selected_sram(sram) != 0) {
                return send_error_frame(req->request_id, "SRAM_CAPTURE_FAILED", "Could not capture SRAM", resp_buf, resp_cap, resp_len);
            }
            size_t ones = 0;
            for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
                uint8_t v = sram[i];
                while (v) {
                    ones += (size_t)(v & 1u);
                    v >>= 1;
                }
            }
            uint32_t ones_pct = (uint32_t)((ones * 100u) / (BTP3_PUF_SRAM_BYTES * 8u));
            if (ones_pct < 20u || ones_pct > 80u) {
                btp3_secure_zeroize(sram, sizeof(sram));
                return send_error_frame(req->request_id, "LOW_SRAM_ENTROPY", "SRAM bit balance out of bounds", resp_buf, resp_cap, resp_len);
            }

            hw_fill_random(secret, sizeof(secret));
            btp3_puf_helper_record_t rec;
            if (btp3_puf_enroll(sram, secret, (const uint8_t *)cred_id, strlen(cred_id), 1u, &rec) != 0 ||
                btp3_helper_data_store(&rec) != 0) {
                btp3_secure_zeroize(sram, sizeof(sram));
                btp3_secure_zeroize(secret, sizeof(secret));
                return send_error_frame(req->request_id, "PUF_ENROLL_FAILED", "PUF enrollment failed", resp_buf, resp_cap, resp_len);
            }
            btp3_secure_zeroize(secret, sizeof(secret));

            uint8_t dev_scalar[32];
            if (btp3_puf_reconstruct_scalar(sram, &rec, (const uint8_t *)cred_id, strlen(cred_id), dev_scalar) != 0) {
                btp3_secure_zeroize(sram, sizeof(sram));
                btp3_secure_zeroize(dev_scalar, sizeof(dev_scalar));
                return send_error_frame(req->request_id, "PUF_SELFCHECK_FAILED", "Immediate PUF reconstruction failed", resp_buf, resp_cap, resp_len);
            }
            btp3_secure_zeroize(sram, sizeof(sram));

            char pop_msg[160];
            int pop_len = snprintf(pop_msg, sizeof(pop_msg), "BTP3-ENROLL-DEVICE-V1|%s", nonce_str);
            if (pop_len <= 0 || (size_t)pop_len >= sizeof(pop_msg)) {
                btp3_secure_zeroize(dev_scalar, sizeof(dev_scalar));
                return send_error_frame(req->request_id, "ENROLL_FAILED", "Nonce too long", resp_buf, resp_cap, resp_len);
            }

            uint8_t pop_sig[64];
            int sign_rc = btp3_device_sign_challenge(dev_scalar, (const uint8_t *)pop_msg, (size_t)pop_len, pop_sig);
            btp3_secure_zeroize(dev_scalar, sizeof(dev_scalar));
            if (sign_rc != 0) {
                return send_error_frame(req->request_id, "DEVICE_SIGN_FAILED", "PoP signing failed", resp_buf, resp_cap, resp_len);
            }

            memset(s_credential_id, 0, sizeof(s_credential_id));
            strncpy(s_credential_id, cred_id, sizeof(s_credential_id) - 1);
            s_monotonic_counter = 0;
            s_nonce_head = 0;
            s_nonce_count = 0;
            memset(s_seen_nonces, 0, sizeof(s_seen_nonces));
            hw_persist_cred_and_counter();

            if (btp3_cbor_write_map_header(&w, 5) != 0 ||
                btp3_cbor_write_uint(&w, 1) != 0 || btp3_cbor_write_text(&w, s_credential_id) != 0 ||
                btp3_cbor_write_uint(&w, 2) != 0 || btp3_cbor_write_bytes(&w, rec.expected_device_pub65, 65) != 0 ||
                btp3_cbor_write_uint(&w, 3) != 0 || btp3_cbor_write_bytes(&w, pop_sig, 64) != 0 ||
                btp3_cbor_write_uint(&w, 4) != 0 || btp3_cbor_write_uint(&w, rec.key_version) != 0 ||
                btp3_cbor_write_uint(&w, 5) != 0 || btp3_cbor_write_uint(&w, ones_pct) != 0) {
                return -1;
            }
            return btp3_encode_frame(BTP3_MSG_ENROLL_RESP, req->request_id, p, (uint16_t)w.len, resp_buf, resp_cap, resp_len);
        }

        default:
            return send_error_frame(req->request_id, "UNKNOWN_CMD", "Unsupported command", resp_buf, resp_cap, resp_len);
    }
}
