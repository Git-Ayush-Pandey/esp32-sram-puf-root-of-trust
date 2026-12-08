#include "../puf/puf.h"
#include "../crypto/crypto.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    uint8_t sram_ref[BTP3_PUF_SRAM_BYTES];
    uint8_t secret[BTP3_PUF_SECRET_BYTES];
    for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
        sram_ref[i] = (uint8_t)((i * 73u + 19u) & 0xFFu);
    }
    for (size_t i = 0; i < BTP3_PUF_SECRET_BYTES; i++) {
        secret[i] = (uint8_t)(0xA0u + i);
    }

    const char *ctx = "cred_puf_test_01";
    btp3_puf_helper_record_t helper;
    assert(btp3_puf_enroll(sram_ref, secret, (const uint8_t *)ctx, strlen(ctx), 1u, &helper) == 0);
    assert(btp3_helper_data_store(&helper) == 0);

    /* Nominal reconstruction (0% BER) */
    uint8_t scalar_nom[32];
    assert(btp3_puf_reconstruct_scalar(sram_ref, &helper, (const uint8_t *)ctx, strlen(ctx), scalar_nom) == 0);

    /* Noisy reconstruction: flip 1 bit in every 5-bit repetition block (20% bit errors!) */
    uint8_t sram_noisy[BTP3_PUF_SRAM_BYTES];
    memcpy(sram_noisy, sram_ref, BTP3_PUF_SRAM_BYTES);
    for (size_t bit = 0; bit < BTP3_PUF_SRAM_BYTES * 8u; bit += 5u) {
        sram_noisy[bit >> 3] ^= (uint8_t)(1u << (bit & 7u));
    }
    uint8_t scalar_noisy[32];
    assert(btp3_puf_reconstruct_scalar(sram_noisy, &helper, (const uint8_t *)ctx, strlen(ctx), scalar_noisy) == 0);
    assert(memcmp(scalar_nom, scalar_noisy, 32) == 0);

    /* Different device SRAM (uncorrelated) must fail closed! */
    uint8_t wrong_sram[BTP3_PUF_SRAM_BYTES];
    for (size_t i = 0; i < BTP3_PUF_SRAM_BYTES; i++) {
        wrong_sram[i] = (uint8_t)(sram_ref[i] ^ 0xFFu);
    }
    uint8_t scalar_wrong[32];
    assert(btp3_puf_reconstruct_scalar(wrong_sram, &helper, (const uint8_t *)ctx, strlen(ctx), scalar_wrong) != 0);

    /* Invalid helper record version must fail closed! */
    btp3_puf_helper_record_t bad_ver = helper;
    bad_ver.version = 99u;
    assert(btp3_puf_reconstruct_scalar(sram_ref, &bad_ver, (const uint8_t *)ctx, strlen(ctx), scalar_wrong) != 0);

    printf("test_puf_reconstruction: PASS\n");
    return 0;
}
