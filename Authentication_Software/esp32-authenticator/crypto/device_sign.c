#include "crypto.h"
#include "p256_portable.h"

int btp3_device_sign_challenge(const uint8_t device_scalar32[32],
                               const uint8_t *challenge_bytes, size_t challenge_len,
                               uint8_t sig64[64]) {
    if (!device_scalar32 || !challenge_bytes || !sig64) return -1;
    return btp3_p256_sign_sha256(device_scalar32, challenge_bytes, challenge_len, sig64);
}

int btp3_device_derive_pubkey(const uint8_t device_scalar32[32], uint8_t pub65[65]) {
    if (!device_scalar32 || !pub65) return -1;
    return btp3_p256_derive_pubkey(device_scalar32, pub65);
}
