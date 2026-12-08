#include "puf.h"
#include "../crypto/crypto.h"
#include "../crypto/p256_portable.h"
#include "../protocol/serial_frame.h"
#include <stdio.h>
#include <string.h>

static uint8_t hamming74_encode_nibble(uint8_t nib) {
    uint8_t d0 = (nib >> 0) & 1u;
    uint8_t d1 = (nib >> 1) & 1u;
    uint8_t d2 = (nib >> 2) & 1u;
    uint8_t d3 = (nib >> 3) & 1u;
    uint8_t p0 = d0 ^ d1 ^ d3;
    uint8_t p1 = d0 ^ d2 ^ d3;
    uint8_t p2 = d1 ^ d2 ^ d3;
    return (uint8_t)((p0 << 0) | (p1 << 1) | (d0 << 2) | (p2 << 3) | (d1 << 4) | (d2 << 5) | (d3 << 6));
}

static uint8_t hamming74_decode_word(uint8_t cw) {
    uint8_t b1 = (cw >> 0) & 1u;
    uint8_t b2 = (cw >> 1) & 1u;
    uint8_t b3 = (cw >> 2) & 1u;
    uint8_t b4 = (cw >> 3) & 1u;
    uint8_t b5 = (cw >> 4) & 1u;
    uint8_t b6 = (cw >> 5) & 1u;
    uint8_t b7 = (cw >> 6) & 1u;
    uint8_t s1 = b1 ^ b3 ^ b5 ^ b7;
    uint8_t s2 = b2 ^ b3 ^ b6 ^ b7;
    uint8_t s4 = b4 ^ b5 ^ b6 ^ b7;
    uint8_t syn = (uint8_t)((s4 << 2) | (s2 << 1) | s1);
    if (syn != 0u) {
        cw ^= (uint8_t)(1u << (syn - 1u));
    }
    uint8_t d0 = (cw >> 2) & 1u;
    uint8_t d1 = (cw >> 4) & 1u;
    uint8_t d2 = (cw >> 5) & 1u;
    uint8_t d3 = (cw >> 6) & 1u;
    return (uint8_t)(d0 | (d1 << 1) | (d2 << 2) | (d3 << 3));
}

static void encode_secret_to_mask(const uint8_t secret32[BTP3_PUF_SECRET_BYTES],
                                  uint8_t out_mask[BTP3_PUF_SRAM_BYTES]) {
    memset(out_mask, 0, BTP3_PUF_SRAM_BYTES);
    size_t bit_idx = 0;
    for (size_t i = 0; i < BTP3_PUF_SECRET_BYTES; i++) {
        uint8_t nibs[2] = { (uint8_t)(secret32[i] & 0x0Fu), (uint8_t)((secret32[i] >> 4) & 0x0Fu) };
        for (int n = 0; n < 2; n++) {
            uint8_t cw = hamming74_encode_nibble(nibs[n]);
            for (int b = 0; b < (int)BTP3_PUF_HAMMING_BITS; b++) {
                uint8_t bit_val = (cw >> b) & 1u;
                for (int r = 0; r < (int)BTP3_PUF_REP_FACTOR; r++) {
                    if (bit_val) {
                        out_mask[bit_idx >> 3] |= (uint8_t)(1u << (bit_idx & 7u));
                    }
                    bit_idx++;
                }
            }
        }
    }
}

static void decode_mask_to_secret(const uint8_t mask[BTP3_PUF_SRAM_BYTES],
                                  uint8_t out_secret32[BTP3_PUF_SECRET_BYTES]) {
    size_t bit_idx = 0;
    for (size_t i = 0; i < BTP3_PUF_SECRET_BYTES; i++) {
        uint8_t nibs[2] = {0, 0};
        for (int n = 0; n < 2; n++) {
            uint8_t cw = 0;
            for (int b = 0; b < (int)BTP3_PUF_HAMMING_BITS; b++) {
                int ones = 0;
                for (int r = 0; r < (int)BTP3_PUF_REP_FACTOR; r++) {
                    if ((mask[bit_idx >> 3] >> (bit_idx & 7u)) & 1u) {
                        ones++;
                    }
                    bit_idx++;
                }
                if (ones > (int)(BTP3_PUF_REP_FACTOR / 2u)) {
                    cw |= (uint8_t)(1u << b);
                }
            }
            nibs[n] = hamming74_decode_word(cw);
        }
        out_secret32[i] = (uint8_t)(nibs[0] | (nibs[1] << 4));
    }
}

static int kdf_derive_device_scalar(const uint8_t secret32[BTP3_PUF_SECRET_BYTES],
                                    const uint8_t *device_ctx, size_t ctx_len,
                                    uint32_t key_version,
                                    uint8_t out_scalar32[32]) {
    uint8_t prk[32];
    btp3_hmac_sha256(device_ctx, ctx_len, secret32, BTP3_PUF_SECRET_BYTES, prk);

    uint8_t info[64];
    int n = snprintf((char *)info, sizeof(info), "BTP3-PUF-P256-V1|%u", (unsigned)key_version);
    if (n < 0 || (size_t)n + 1 > sizeof(info)) {
        btp3_secure_zeroize(prk, sizeof(prk));
        btp3_secure_zeroize(out_scalar32, 32);
        return -1;
    }
    info[n] = 0x01;
    btp3_hmac_sha256(prk, 32, info, (size_t)n + 1, out_scalar32);
    btp3_secure_zeroize(prk, sizeof(prk));
    return 0;
}

int btp3_puf_enroll(const uint8_t sram_ref[BTP3_PUF_SRAM_BYTES],
                    const uint8_t secret32[BTP3_PUF_SECRET_BYTES],
                    const uint8_t *device_ctx, size_t ctx_len,
                    uint32_t key_version,
                    btp3_puf_helper_record_t *out_rec) {
    if (!sram_ref || !secret32 || !device_ctx || !out_rec) return -1;
    uint8_t mask[BTP3_PUF_SRAM_BYTES];
    encode_secret_to_mask(secret32, mask);

    memset(out_rec, 0, sizeof(*out_rec));
    out_rec->version = 1;
    out_rec->key_version = key_version;
    for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
        out_rec->helper_data[i] = (uint8_t)(mask[i] ^ sram_ref[i]);
    }
    out_rec->helper_crc32 = btp3_crc32(out_rec->helper_data, BTP3_PUF_SRAM_BYTES);

    uint8_t scalar[32];
    int kdf_rc = kdf_derive_device_scalar(secret32, device_ctx, ctx_len, key_version, scalar);
    int rc = (kdf_rc == 0) ? btp3_device_derive_pubkey(scalar, out_rec->expected_device_pub65) : -1;
    btp3_secure_zeroize(scalar, sizeof(scalar));
    btp3_secure_zeroize(mask, sizeof(mask));
    if (rc != 0) return -1;

    out_rec->valid = 1;
    return 0;
}

int btp3_puf_reconstruct_scalar(const uint8_t sram_noisy[BTP3_PUF_SRAM_BYTES],
                                const btp3_puf_helper_record_t *rec,
                                const uint8_t *device_ctx, size_t ctx_len,
                                uint8_t out_scalar32[32]) {
    if (!sram_noisy || !rec || !device_ctx || !out_scalar32) return -1;
    if (rec->version != 1u || !btp3_helper_data_verify_crc(rec)) return -1;

    uint8_t noisy_mask[BTP3_PUF_SRAM_BYTES];
    uint8_t secret[BTP3_PUF_SECRET_BYTES];
    for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
        noisy_mask[i] = (uint8_t)(sram_noisy[i] ^ rec->helper_data[i]);
    }
    decode_mask_to_secret(noisy_mask, secret);
    int kdf_rc = kdf_derive_device_scalar(secret, device_ctx, ctx_len, rec->key_version, out_scalar32);

    /* Fail closed if reconstructed scalar does not yield enrolled public key */
    uint8_t derived_pub[65];
    int rc = (kdf_rc == 0) ? btp3_device_derive_pubkey(out_scalar32, derived_pub) : -1;
    btp3_secure_zeroize(noisy_mask, sizeof(noisy_mask));
    btp3_secure_zeroize(secret, sizeof(secret));
    if (rc != 0 || memcmp(derived_pub, rec->expected_device_pub65, 65) != 0) {
        btp3_secure_zeroize(out_scalar32, 32);
        return -1;
    }
    return 0;
}
