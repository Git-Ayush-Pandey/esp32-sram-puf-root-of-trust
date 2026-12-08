#include "../crypto/p256_portable.h"
#include "../crypto/crypto.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    /* 1. NIST FIPS 180-4 SHA-256("abc") test vector */
    const uint8_t abc[] = "abc";
    const uint8_t expected_sha[32] = {
        0xba, 0x78, 0x16, 0xbf, 0x8f, 0x01, 0xcf, 0xea,
        0x41, 0x41, 0x40, 0xde, 0x5d, 0xae, 0x22, 0x23,
        0xb0, 0x03, 0x61, 0xa3, 0x96, 0x17, 0x7a, 0x9c,
        0xb4, 0x10, 0xff, 0x61, 0xf2, 0x00, 0x15, 0xad
    };
    uint8_t digest[32];
    btp3_sha256(abc, 3, digest);
    assert(memcmp(digest, expected_sha, 32) == 0);

    /* 2. P-256 sign & verify + tamper rejection */
    uint8_t scalar[32];
    for (int i = 0; i < 32; i++) scalar[i] = (uint8_t)(i + 1);
    uint8_t pub[65];
    assert(btp3_device_derive_pubkey(scalar, pub) == 0);
    assert(pub[0] == 0x04);

    const uint8_t msg[] = "BTP3-CHALLENGE-VECTOR";
    uint8_t sig[64];
    assert(btp3_device_sign_challenge(scalar, msg, sizeof(msg) - 1, sig) == 0);
    assert(btp3_verify_idp_signature(pub, msg, sizeof(msg) - 1, sig) == 1);

    /* Tampered message must fail */
    uint8_t bad_msg[] = "BTP3-CHALLENGE-VECT0R";
    assert(btp3_verify_idp_signature(pub, bad_msg, sizeof(bad_msg) - 1, sig) == 0);

    /* Tampered signature must fail */
    sig[10] ^= 0x01u;
    assert(btp3_verify_idp_signature(pub, msg, sizeof(msg) - 1, sig) == 0);

    printf("test_crypto_vectors: PASS\n");
    return 0;
}
