#ifndef BTP3_CRYPTO_H
#define BTP3_CRYPTO_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void btp3_secure_zeroize(void *ptr, size_t len);

int btp3_verify_idp_signature(const uint8_t idp_pub65[65],
                              const uint8_t *challenge_bytes, size_t challenge_len,
                              const uint8_t sig64[64]);

int btp3_verify_host_signature(const uint8_t host_pub65[65],
                               const uint8_t *challenge_bytes, size_t challenge_len,
                               const uint8_t sig64[64]);

int btp3_device_sign_challenge(const uint8_t device_scalar32[32],
                               const uint8_t *challenge_bytes, size_t challenge_len,
                               uint8_t sig64[64]);

int btp3_device_derive_pubkey(const uint8_t device_scalar32[32], uint8_t pub65[65]);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_CRYPTO_H */
