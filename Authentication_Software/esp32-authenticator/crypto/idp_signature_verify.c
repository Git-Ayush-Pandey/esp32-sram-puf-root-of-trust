#include "crypto.h"
#include "p256_portable.h"

int btp3_verify_idp_signature(const uint8_t idp_pub65[65],
                              const uint8_t *challenge_bytes, size_t challenge_len,
                              const uint8_t sig64[64]) {
    if (!idp_pub65 || !challenge_bytes || !sig64) return 0;
    return btp3_p256_verify_sha256(idp_pub65, challenge_bytes, challenge_len, sig64);
}
