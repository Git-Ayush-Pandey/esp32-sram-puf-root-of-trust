#ifndef BTP3_P256_PORTABLE_H
#define BTP3_P256_PORTABLE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void btp3_sha256(const uint8_t *data, size_t len, uint8_t out32[32]);
void btp3_hmac_sha256(const uint8_t *key, size_t key_len,
                      const uint8_t *data, size_t data_len,
                      uint8_t out32[32]);

/* Derive 65-byte uncompressed public key (0x04 || x || y) from 32-byte big-endian scalar.
 * Reduces scalar into [1, n-1] identically to Python private_key_from_scalar. */
int btp3_p256_derive_pubkey(const uint8_t scalar32[32], uint8_t pub65[65]);

/* Deterministic RFC 6979 ECDSA P-256 / SHA-256 signature -> 64-byte (r || s). */
int btp3_p256_sign_sha256(const uint8_t scalar32[32],
                          const uint8_t *msg, size_t msg_len,
                          uint8_t sig64[64]);

/* Verify 64-byte (r || s) ECDSA P-256 / SHA-256 signature against 65-byte pubkey. Returns 1 on valid, 0 on invalid. */
int btp3_p256_verify_sha256(const uint8_t pub65[65],
                            const uint8_t *msg, size_t msg_len,
                            const uint8_t sig64[64]);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_P256_PORTABLE_H */
