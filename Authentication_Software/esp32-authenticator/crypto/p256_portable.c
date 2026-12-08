#include "p256_portable.h"
#include "crypto.h"
#include <string.h>

/* ---------------- SHA-256 & HMAC-SHA256 ---------------- */

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32 - n));
}

static const uint32_t SHA256_K[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
    0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
    0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
    0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
    0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
    0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u, 0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

typedef struct {
    uint32_t state[8];
    uint64_t count;
    uint8_t buf[64];
} sha256_ctx_t;

static void sha256_transform(uint32_t state[8], const uint8_t block[64]) {
    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        w[i] = ((uint32_t)block[i * 4] << 24) |
               ((uint32_t)block[i * 4 + 1] << 16) |
               ((uint32_t)block[i * 4 + 2] << 8) |
               ((uint32_t)block[i * 4 + 3]);
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = rotr32(w[i - 15], 7) ^ rotr32(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = rotr32(w[i - 2], 17) ^ rotr32(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; i++) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t temp1 = h + S1 + ch + SHA256_K[i] + w[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = S0 + maj;
        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }
    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
    btp3_secure_zeroize(w, sizeof(w));
}

static void sha256_init(sha256_ctx_t *ctx) {
    ctx->state[0] = 0x6a09e667u; ctx->state[1] = 0xbb67ae85u;
    ctx->state[2] = 0x3c6ef372u; ctx->state[3] = 0xa54ff53au;
    ctx->state[4] = 0x510e527fu; ctx->state[5] = 0x9b05688cu;
    ctx->state[6] = 0x1f83d9abu; ctx->state[7] = 0x5be0cd19u;
    ctx->count = 0;
}

static void sha256_update(sha256_ctx_t *ctx, const uint8_t *data, size_t len) {
    size_t idx = (size_t)(ctx->count & 63u);
    ctx->count += len;
    size_t i = 0;
    if (idx > 0 && idx + len >= 64) {
        memcpy(ctx->buf + idx, data, 64 - idx);
        sha256_transform(ctx->state, ctx->buf);
        i = 64 - idx;
        idx = 0;
    }
    while (i + 64 <= len) {
        sha256_transform(ctx->state, data + i);
        i += 64;
    }
    if (i < len) {
        memcpy(ctx->buf + idx, data + i, len - i);
    }
}

static void sha256_final(sha256_ctx_t *ctx, uint8_t out[32]) {
    uint64_t bit_len = ctx->count * 8u;
    uint8_t pad = 0x80u;
    sha256_update(ctx, &pad, 1);
    uint8_t zero = 0x00u;
    while ((ctx->count & 63u) != 56u) {
        sha256_update(ctx, &zero, 1);
    }
    uint8_t len_be[8];
    for (int i = 0; i < 8; i++) {
        len_be[i] = (uint8_t)(bit_len >> (56 - 8 * i));
    }
    sha256_update(ctx, len_be, 8);
    for (int i = 0; i < 8; i++) {
        out[i * 4 + 0] = (uint8_t)(ctx->state[i] >> 24);
        out[i * 4 + 1] = (uint8_t)(ctx->state[i] >> 16);
        out[i * 4 + 2] = (uint8_t)(ctx->state[i] >> 8);
        out[i * 4 + 3] = (uint8_t)(ctx->state[i]);
    }
    btp3_secure_zeroize(ctx, sizeof(*ctx));
}


void btp3_sha256(const uint8_t *data, size_t len, uint8_t out32[32]) {
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, data, len);
    sha256_final(&ctx, out32);
}

void btp3_hmac_sha256(const uint8_t *key, size_t key_len,
                      const uint8_t *data, size_t data_len,
                      uint8_t out32[32]) {
    uint8_t k_pad[64];
    uint8_t k_hash[32];
    memset(k_pad, 0, sizeof(k_pad));
    if (key_len > 64) {
        btp3_sha256(key, key_len, k_hash);
        memcpy(k_pad, k_hash, 32);
    } else if (key_len > 0) {
        memcpy(k_pad, key, key_len);
    }

    uint8_t ipad[64], opad[64];
    for (int i = 0; i < 64; i++) {
        ipad[i] = k_pad[i] ^ 0x36u;
        opad[i] = k_pad[i] ^ 0x5cu;
    }

    sha256_ctx_t ctx;
    uint8_t inner[32];
    sha256_init(&ctx);
    sha256_update(&ctx, ipad, 64);
    sha256_update(&ctx, data, data_len);
    sha256_final(&ctx, inner);

    sha256_init(&ctx);
    sha256_update(&ctx, opad, 64);
    sha256_update(&ctx, inner, 32);
    sha256_final(&ctx, out32);

    btp3_secure_zeroize(k_pad, sizeof(k_pad));
    btp3_secure_zeroize(k_hash, sizeof(k_hash));
    btp3_secure_zeroize(ipad, sizeof(ipad));
    btp3_secure_zeroize(opad, sizeof(opad));
    btp3_secure_zeroize(inner, sizeof(inner));
}

/* ---------------- 256-bit unsigned integer (8 x uint32 little-endian limbs) ---------------- */

typedef struct {
    uint32_t v[8];
} u256_t;

/* P-256 prime p = 2^256 - 2^224 + 2^192 + 2^96 - 1 */
static const u256_t P256_P = {{
    0xFFFFFFFFu, 0xFFFFFFFFu, 0xFFFFFFFFu, 0x00000000u,
    0x00000000u, 0x00000000u, 0x00000001u, 0xFFFFFFFFu
}};

/* P-256 order n */
static const u256_t P256_N = {{
    0xFC632551u, 0xF3B9CAC2u, 0xA7179E84u, 0xBCE6FAADu,
    0xFFFFFFFFu, 0xFFFFFFFFu, 0x00000000u, 0xFFFFFFFFu
}};

/* P-256 curve parameter b */
static const u256_t P256_B = {{
    0x27D2604Bu, 0x3BCE3C3Eu, 0xCC53B0F6u, 0x651D06B0u,
    0x769886BCu, 0xB3EBBD55u, 0xAA3A93E7u, 0x5AC635D8u
}};

/* Generator Gx, Gy */
static const u256_t P256_GX = {{
    0xD898C296u, 0xF4A13945u, 0x2DEB33A0u, 0x77037D81u,
    0x63A440F2u, 0xF8BCE6E5u, 0xE12C4247u, 0x6B17D1F2u
}};

static const u256_t P256_GY = {{
    0x37BF51F5u, 0xCBB64068u, 0x6B315ECEu, 0x2BCE3357u,
    0x7C0F9E16u, 0x8EE7EB4Au, 0xFE1A7F9Bu, 0x4FE342E2u
}};

static void u256_from_be(u256_t *out, const uint8_t be[32]) {
    for (int i = 0; i < 8; i++) {
        int off = (7 - i) * 4;
        out->v[i] = ((uint32_t)be[off] << 24) |
                    ((uint32_t)be[off + 1] << 16) |
                    ((uint32_t)be[off + 2] << 8) |
                    ((uint32_t)be[off + 3]);
    }
}

static void u256_to_be(const u256_t *a, uint8_t be[32]) {
    for (int i = 0; i < 8; i++) {
        int off = (7 - i) * 4;
        be[off + 0] = (uint8_t)(a->v[i] >> 24);
        be[off + 1] = (uint8_t)(a->v[i] >> 16);
        be[off + 2] = (uint8_t)(a->v[i] >> 8);
        be[off + 3] = (uint8_t)(a->v[i]);
    }
}

static int u256_is_zero(const u256_t *a) {
    uint32_t acc = 0;
    for (int i = 0; i < 8; i++) acc |= a->v[i];
    return acc == 0;
}

static int u256_cmp(const u256_t *a, const u256_t *b) {
    for (int i = 7; i >= 0; i--) {
        if (a->v[i] > b->v[i]) return 1;
        if (a->v[i] < b->v[i]) return -1;
    }
    return 0;
}

static uint32_t u256_add(u256_t *r, const u256_t *a, const u256_t *b) {
    uint64_t carry = 0;
    for (int i = 0; i < 8; i++) {
        uint64_t sum = (uint64_t)a->v[i] + b->v[i] + carry;
        r->v[i] = (uint32_t)sum;
        carry = sum >> 32;
    }
    return (uint32_t)carry;
}

static uint32_t u256_sub(u256_t *r, const u256_t *a, const u256_t *b) {
    uint64_t borrow = 0;
    for (int i = 0; i < 8; i++) {
        uint64_t diff = (uint64_t)a->v[i] - b->v[i] - borrow;
        r->v[i] = (uint32_t)diff;
        borrow = (diff >> 63) & 1u;
    }
    return (uint32_t)borrow;
}

static void mod_add(u256_t *r, const u256_t *a, const u256_t *b, const u256_t *m) {
    uint32_t c = u256_add(r, a, b);
    if (c || u256_cmp(r, m) >= 0) {
        u256_sub(r, r, m);
    }
}

static void mod_sub(u256_t *r, const u256_t *a, const u256_t *b, const u256_t *m) {
    if (u256_sub(r, a, b)) {
        u256_add(r, r, m);
    }
}

/* Fast NIST P-256 Solinas reduction (FIPS 186-4 D.2.3) for prime P256_P */
static void mod_reduce_p256_p(u256_t *r, const uint64_t prod[16]) {
    int64_t c[16];
    for (int i = 0; i < 16; i++) {
        c[i] = (int64_t)(uint32_t)prod[i];
    }
    int64_t acc[8];
    acc[0] = c[0] + c[8] + c[9] - c[11] - c[12] - c[13] - c[14];
    acc[1] = c[1] + c[9] + c[10] - c[12] - c[13] - c[14] - c[15];
    acc[2] = c[2] + c[10] + c[11] - c[13] - c[14] - c[15];
    acc[3] = c[3] + 2 * c[11] + 2 * c[12] + c[13] - c[8] - c[9] - c[15];
    acc[4] = c[4] + 2 * c[12] + 2 * c[13] + c[14] - c[9] - c[10];
    acc[5] = c[5] + 2 * c[13] + 2 * c[14] + c[15] - c[10] - c[11];
    acc[6] = c[6] + 3 * c[14] + 2 * c[15] + c[13] - c[8] - c[9];
    acc[7] = c[7] + 3 * c[15] + c[8] - c[10] - c[11] - c[12] - c[13];

    for (;;) {
        int64_t carry = 0;
        for (int i = 0; i < 8; i++) {
            int64_t v = acc[i] + carry;
            uint32_t low = (uint32_t)(uint64_t)v;
            int64_t rem = v - (int64_t)low;
            acc[i] = (int64_t)low;
            carry = (rem >= 0) ? (int64_t)((uint64_t)rem >> 32) : -(int64_t)((uint64_t)(-rem) >> 32);
        }
        if (carry == 0) {
            break;
        }
        /* Fold carry * 2^256 == carry * (2^224 - 2^192 - 2^96 + 1) mod p */
        acc[0] += carry;
        acc[3] -= carry;
        acc[6] -= carry;
        acc[7] += carry;
    }

    for (int i = 0; i < 8; i++) {
        r->v[i] = (uint32_t)acc[i];
    }
    if (u256_cmp(r, &P256_P) >= 0) {
        u256_sub(r, r, &P256_P);
    }
}

/* Word-wise modular reduction when top limb m->v[7] == 0xFFFFFFFF (covers P256_N and P256_P) */
static void mod_reduce_top_ones(u256_t *r, const uint64_t prod[16], const u256_t *m) {
    uint32_t u[17];
    for (int i = 0; i < 16; i++) {
        u[i] = (uint32_t)prod[i];
    }
    u[16] = 0;

    for (int k = 8; k >= 0; k--) {
        if (k < 8 && u[k + 8] > 0) {
            uint32_t q = u[k + 8];
            uint64_t borrow = 0;
            for (int i = 0; i < 8; i++) {
                uint64_t p_term = (uint64_t)q * m->v[i] + borrow;
                uint32_t p_lo = (uint32_t)p_term;
                borrow = p_term >> 32;
                if (u[k + i] < p_lo) {
                    u[k + i] = (uint32_t)((uint64_t)u[k + i] + 0x100000000ull - p_lo);
                    borrow += 1;
                } else {
                    u[k + i] -= p_lo;
                }
            }
            u[k + 8] -= (uint32_t)borrow;
        }
        for (;;) {
            int ge = (u[k + 8] > 0);
            if (!ge) {
                for (int i = 7; i >= 0; i--) {
                    if (u[k + i] > m->v[i]) { ge = 1; break; }
                    if (u[k + i] < m->v[i]) { break; }
                    if (i == 0) { ge = 1; }
                }
            }
            if (!ge) {
                break;
            }
            uint64_t borrow = 0;
            for (int i = 0; i < 8; i++) {
                uint64_t diff = (uint64_t)u[k + i] - m->v[i] - borrow;
                u[k + i] = (uint32_t)diff;
                borrow = (diff >> 63) & 1u;
            }
            u[k + 8] -= (uint32_t)borrow;
        }
    }

    for (int i = 0; i < 8; i++) {
        r->v[i] = u[i];
    }
}

/* Modular multiplication via 512-bit product + fast reduction */
static void mod_mul(u256_t *r, const u256_t *a, const u256_t *b, const u256_t *m) {
    uint64_t prod[16] = {0};
    for (int i = 0; i < 8; i++) {
        uint64_t carry = 0;
        for (int j = 0; j < 8; j++) {
            uint64_t cur = prod[i + j] + (uint64_t)a->v[i] * b->v[j] + carry;
            prod[i + j] = cur & 0xFFFFFFFFu;
            carry = cur >> 32;
        }
        prod[i + 8] += carry;
    }
    if (m == &P256_P) {
        mod_reduce_p256_p(r, prod);
        return;
    }
    if (m->v[7] == 0xFFFFFFFFu) {
        mod_reduce_top_ones(r, prod, m);
        return;
    }
    u256_t rem = {{0}};
    for (int bit = 511; bit >= 0; bit--) {
        uint32_t carry = 0;
        for (int i = 0; i < 8; i++) {
            uint32_t next_carry = rem.v[i] >> 31;
            rem.v[i] = (rem.v[i] << 1) | carry;
            carry = next_carry;
        }
        uint32_t b_val = (uint32_t)((prod[bit >> 5] >> (bit & 31)) & 1u);
        rem.v[0] |= b_val;
        if (carry || u256_cmp(&rem, m) >= 0) {
            u256_sub(&rem, &rem, m);
        }
    }
    *r = rem;
}

static void mod_sqr(u256_t *r, const u256_t *a, const u256_t *m) {
    mod_mul(r, a, a, m);
}

/* Modular inverse via Fermat's Little Theorem: a^(m-2) mod m (works for prime p and prime n) */
static void mod_inv(u256_t *r, const u256_t *a, const u256_t *m) {
    u256_t two = {{2, 0, 0, 0, 0, 0, 0, 0}};
    u256_t exp;
    u256_sub(&exp, m, &two);
    u256_t res = {{1, 0, 0, 0, 0, 0, 0, 0}};
    u256_t base = *a;
    for (int bit = 0; bit < 256; bit++) {
        if ((exp.v[bit >> 5] >> (bit & 31)) & 1u) {
            mod_mul(&res, &res, &base, m);
        }
        mod_sqr(&base, &base, m);
    }
    *r = res;
}

/* ---------------- Jacobian Elliptic Curve Points on P-256 ---------------- */

typedef struct {
    u256_t x;
    u256_t y;
    u256_t z;
    int infinity;
} jpoint_t;

static void point_double(jpoint_t *r, const jpoint_t *p) {
    if (p->infinity || u256_is_zero(&p->y)) {
        r->infinity = 1;
        return;
    }
    jpoint_t out;
    /* Standard Jacobian doubling for a = -3 */
    u256_t S, M, T, Y2, Z2, XmZ2, XpZ2;
    mod_sqr(&Z2, &p->z, &P256_P);
    mod_sub(&XmZ2, &p->x, &Z2, &P256_P);
    mod_add(&XpZ2, &p->x, &Z2, &P256_P);
    mod_mul(&M, &XmZ2, &XpZ2, &P256_P);
    mod_add(&T, &M, &M, &P256_P);
    mod_add(&M, &T, &M, &P256_P); /* M = 3*(X-Z^2)*(X+Z^2) */

    mod_sqr(&Y2, &p->y, &P256_P);
    mod_mul(&S, &p->x, &Y2, &P256_P);
    mod_add(&S, &S, &S, &P256_P);
    mod_add(&S, &S, &S, &P256_P); /* S = 4*X*Y^2 */

    mod_sqr(&out.x, &M, &P256_P);
    mod_add(&T, &S, &S, &P256_P);
    mod_sub(&out.x, &out.x, &T, &P256_P); /* X' = M^2 - 2*S */

    u256_t Y4, SmX;
    mod_sub(&SmX, &S, &out.x, &P256_P);
    mod_mul(&T, &M, &SmX, &P256_P);
    mod_sqr(&Y4, &Y2, &P256_P);
    mod_add(&Y4, &Y4, &Y4, &P256_P);
    mod_add(&Y4, &Y4, &Y4, &P256_P);
    mod_add(&Y4, &Y4, &Y4, &P256_P); /* 8*Y^4 */
    mod_sub(&out.y, &T, &Y4, &P256_P);

    mod_mul(&out.z, &p->y, &p->z, &P256_P);
    mod_add(&out.z, &out.z, &out.z, &P256_P); /* Z' = 2*Y*Z */
    out.infinity = 0;
    *r = out;
}

static void point_add(jpoint_t *r, const jpoint_t *p, const jpoint_t *q) {
    if (p->infinity) { *r = *q; return; }
    if (q->infinity) { *r = *p; return; }

    u256_t Z1Z1, Z2Z2, U1, U2, S1, S2, H, I, J, rr, V, t;
    mod_sqr(&Z1Z1, &p->z, &P256_P);
    mod_sqr(&Z2Z2, &q->z, &P256_P);
    mod_mul(&U1, &p->x, &Z2Z2, &P256_P);
    mod_mul(&U2, &q->x, &Z1Z1, &P256_P);
    mod_mul(&t, &q->z, &Z2Z2, &P256_P);
    mod_mul(&S1, &p->y, &t, &P256_P);
    mod_mul(&t, &p->z, &Z1Z1, &P256_P);
    mod_mul(&S2, &q->y, &t, &P256_P);

    mod_sub(&H, &U2, &U1, &P256_P);
    mod_sub(&rr, &S2, &S1, &P256_P);

    if (u256_is_zero(&H)) {
        if (u256_is_zero(&rr)) {
            point_double(r, p);
        } else {
            r->infinity = 1;
        }
        return;
    }

    jpoint_t out;
    mod_add(&rr, &rr, &rr, &P256_P); /* r = 2*(S2 - S1) */
    mod_add(&I, &H, &H, &P256_P);
    mod_sqr(&I, &I, &P256_P); /* I = (2*H)^2 */
    mod_mul(&J, &H, &I, &P256_P); /* J = H*I */
    mod_mul(&V, &U1, &I, &P256_P); /* V = U1*I */

    mod_sqr(&out.x, &rr, &P256_P);
    mod_sub(&out.x, &out.x, &J, &P256_P);
    mod_add(&t, &V, &V, &P256_P);
    mod_sub(&out.x, &out.x, &t, &P256_P);

    mod_sub(&t, &V, &out.x, &P256_P);
    mod_mul(&out.y, &rr, &t, &P256_P);
    mod_mul(&t, &S1, &J, &P256_P);
    mod_add(&t, &t, &t, &P256_P);
    mod_sub(&out.y, &out.y, &t, &P256_P);

    mod_add(&t, &p->z, &q->z, &P256_P);
    mod_sqr(&t, &t, &P256_P);
    mod_sub(&t, &t, &Z1Z1, &P256_P);
    mod_sub(&t, &t, &Z2Z2, &P256_P);
    mod_mul(&out.z, &t, &H, &P256_P);
    out.infinity = 0;
    *r = out;
}

static void point_mul(jpoint_t *r, const u256_t *k, const jpoint_t *p) {
    jpoint_t acc;
    memset(&acc, 0, sizeof(acc));
    acc.infinity = 1;
    for (int bit = 255; bit >= 0; bit--) {
        point_double(&acc, &acc);
        if ((k->v[bit >> 5] >> (bit & 31)) & 1u) {
            point_add(&acc, &acc, p);
        }
    }
    *r = acc;
    btp3_secure_zeroize(&acc, sizeof(acc));
}

static int point_to_affine(const jpoint_t *p, u256_t *x_out, u256_t *y_out) {
    if (p->infinity || u256_is_zero(&p->z)) return -1;
    u256_t z_inv, z_inv2, z_inv3;
    mod_inv(&z_inv, &p->z, &P256_P);
    mod_sqr(&z_inv2, &z_inv, &P256_P);
    mod_mul(&z_inv3, &z_inv2, &z_inv, &P256_P);
    mod_mul(x_out, &p->x, &z_inv2, &P256_P);
    mod_mul(y_out, &p->y, &z_inv3, &P256_P);
    return 0;
}

static jpoint_t p256_generator(void) {
    jpoint_t g;
    g.x = P256_GX;
    g.y = P256_GY;
    memset(&g.z, 0, sizeof(g.z));
    g.z.v[0] = 1;
    g.infinity = 0;
    return g;
}

static int point_is_on_curve(const u256_t *x, const u256_t *y) {
    if (u256_cmp(x, &P256_P) >= 0 || u256_cmp(y, &P256_P) >= 0) return 0;
    u256_t y2, x2, x3, three_x, rhs;
    mod_sqr(&y2, y, &P256_P);
    mod_sqr(&x2, x, &P256_P);
    mod_mul(&x3, &x2, x, &P256_P);
    mod_add(&three_x, x, x, &P256_P);
    mod_add(&three_x, &three_x, x, &P256_P);
    mod_sub(&rhs, &x3, &three_x, &P256_P);
    mod_add(&rhs, &rhs, &P256_B, &P256_P);
    return u256_cmp(&y2, &rhs) == 0;
}

/* Reduce 32-byte arbitrary seed into [1, n-1] via (seed mod (n-1)) + 1 */
static void scalar_reduce_n_minus_1(u256_t *d, const uint8_t scalar32[32]) {
    u256_t one = {{1, 0, 0, 0, 0, 0, 0, 0}};
    u256_t n_m1;
    u256_sub(&n_m1, &P256_N, &one);
    u256_from_be(d, scalar32);
    while (u256_cmp(d, &n_m1) >= 0) {
        u256_sub(d, d, &n_m1);
    }
    u256_add(d, d, &one);
}

int btp3_p256_derive_pubkey(const uint8_t scalar32[32], uint8_t pub65[65]) {
    if (!scalar32 || !pub65) return -1;
    u256_t d;
    scalar_reduce_n_minus_1(&d, scalar32);
    jpoint_t g = p256_generator();
    jpoint_t q;
    point_mul(&q, &d, &g);
    u256_t qx, qy;
    int rc = point_to_affine(&q, &qx, &qy);
    btp3_secure_zeroize(&d, sizeof(d));
    if (rc != 0) return -1;
    pub65[0] = 0x04;
    u256_to_be(&qx, pub65 + 1);
    u256_to_be(&qy, pub65 + 33);
    return 0;
}

/* RFC 6979 deterministic k generation for P-256 / SHA-256 */
static void rfc6979_generate_k(const u256_t *d, const uint8_t h1[32], u256_t *k_out) {
    uint8_t x_be[32];
    u256_to_be(d, x_be);

    uint8_t V[32], K[32];
    memset(V, 0x01, 32);
    memset(K, 0x00, 32);

    u256_t h1_int;
    u256_from_be(&h1_int, h1);
    if (u256_cmp(&h1_int, &P256_N) >= 0) {
        u256_sub(&h1_int, &h1_int, &P256_N);
    }
    uint8_t h1_red[32];
    u256_to_be(&h1_int, h1_red);

    uint8_t buf[32 + 1 + 32 + 32];
    memcpy(buf, V, 32);
    buf[32] = 0x00;
    memcpy(buf + 33, x_be, 32);
    memcpy(buf + 65, h1_red, 32);
    btp3_hmac_sha256(K, 32, buf, sizeof(buf), K);
    btp3_hmac_sha256(K, 32, V, 32, V);

    memcpy(buf, V, 32);
    buf[32] = 0x01;
    memcpy(buf + 33, x_be, 32);
    memcpy(buf + 65, h1_red, 32);
    btp3_hmac_sha256(K, 32, buf, sizeof(buf), K);
    btp3_hmac_sha256(K, 32, V, 32, V);

    while (1) {
        btp3_hmac_sha256(K, 32, V, 32, V);
        u256_t cand;
        u256_from_be(&cand, V);
        if (!u256_is_zero(&cand) && u256_cmp(&cand, &P256_N) < 0) {
            *k_out = cand;
            break;
        }
        uint8_t retry[33];
        memcpy(retry, V, 32);
        retry[32] = 0x00;
        btp3_hmac_sha256(K, 32, retry, 33, K);
        btp3_hmac_sha256(K, 32, V, 32, V);
    }
    btp3_secure_zeroize(x_be, sizeof(x_be));
    btp3_secure_zeroize(K, sizeof(K));
    btp3_secure_zeroize(V, sizeof(V));
    btp3_secure_zeroize(buf, sizeof(buf));
    btp3_secure_zeroize(&h1_int, sizeof(h1_int));
    btp3_secure_zeroize(h1_red, sizeof(h1_red));
}

int btp3_p256_sign_sha256(const uint8_t scalar32[32],
                          const uint8_t *msg, size_t msg_len,
                          uint8_t sig64[64]) {
    if (!scalar32 || !sig64 || (!msg && msg_len > 0)) return -1;
    uint8_t hash[32];
    btp3_sha256(msg, msg_len, hash);

    u256_t d, k, r, s, z, k_inv, rd, tmp;
    scalar_reduce_n_minus_1(&d, scalar32);
    u256_from_be(&z, hash);
    if (u256_cmp(&z, &P256_N) >= 0) {
        u256_sub(&z, &z, &P256_N);
    }

    rfc6979_generate_k(&d, hash, &k);
    jpoint_t g = p256_generator();
    jpoint_t kg;
    point_mul(&kg, &k, &g);
    u256_t rx, ry;
    if (point_to_affine(&kg, &rx, &ry) != 0) {
        btp3_secure_zeroize(&d, sizeof(d));
        btp3_secure_zeroize(&k, sizeof(k));
        btp3_secure_zeroize(&kg, sizeof(kg));
        return -1;
    }
    r = rx;
    if (u256_cmp(&r, &P256_N) >= 0) {
        u256_sub(&r, &r, &P256_N);
    }
    if (u256_is_zero(&r)) {
        btp3_secure_zeroize(&d, sizeof(d));
        btp3_secure_zeroize(&k, sizeof(k));
        btp3_secure_zeroize(&kg, sizeof(kg));
        return -1;
    }

    mod_inv(&k_inv, &k, &P256_N);
    mod_mul(&rd, &r, &d, &P256_N);
    mod_add(&tmp, &z, &rd, &P256_N);
    mod_mul(&s, &k_inv, &tmp, &P256_N);

    btp3_secure_zeroize(&d, sizeof(d));
    btp3_secure_zeroize(&k, sizeof(k));
    btp3_secure_zeroize(&k_inv, sizeof(k_inv));
    btp3_secure_zeroize(&rd, sizeof(rd));
    btp3_secure_zeroize(&tmp, sizeof(tmp));
    btp3_secure_zeroize(&kg, sizeof(kg));
    if (u256_is_zero(&s)) return -1;

    u256_to_be(&r, sig64);
    u256_to_be(&s, sig64 + 32);
    return 0;
}

int btp3_p256_verify_sha256(const uint8_t pub65[65],
                            const uint8_t *msg, size_t msg_len,
                            const uint8_t sig64[64]) {
    if (!pub65 || pub65[0] != 0x04 || !sig64 || (!msg && msg_len > 0)) return 0;

    u256_t qx, qy, r, s;
    u256_from_be(&qx, pub65 + 1);
    u256_from_be(&qy, pub65 + 33);
    if (!point_is_on_curve(&qx, &qy)) return 0;

    u256_from_be(&r, sig64);
    u256_from_be(&s, sig64 + 32);
    if (u256_is_zero(&r) || u256_cmp(&r, &P256_N) >= 0) return 0;
    if (u256_is_zero(&s) || u256_cmp(&s, &P256_N) >= 0) return 0;

    uint8_t hash[32];
    btp3_sha256(msg, msg_len, hash);
    u256_t z;
    u256_from_be(&z, hash);
    if (u256_cmp(&z, &P256_N) >= 0) {
        u256_sub(&z, &z, &P256_N);
    }

    u256_t w, u1, u2;
    mod_inv(&w, &s, &P256_N);
    mod_mul(&u1, &z, &w, &P256_N);
    mod_mul(&u2, &r, &w, &P256_N);

    jpoint_t g = p256_generator();
    jpoint_t q;
    q.x = qx;
    q.y = qy;
    memset(&q.z, 0, sizeof(q.z));
    q.z.v[0] = 1;
    q.infinity = 0;

    /* Shamir's joint scalar multiplication for u1*G + u2*Q */
    jpoint_t g_plus_q;
    point_add(&g_plus_q, &g, &q);
    jpoint_t sum;
    memset(&sum, 0, sizeof(sum));
    sum.infinity = 1;
    for (int bit = 255; bit >= 0; bit--) {
        point_double(&sum, &sum);
        uint32_t b1 = (u1.v[bit >> 5] >> (bit & 31)) & 1u;
        uint32_t b2 = (u2.v[bit >> 5] >> (bit & 31)) & 1u;
        if (b1 && b2) {
            point_add(&sum, &sum, &g_plus_q);
        } else if (b1) {
            point_add(&sum, &sum, &g);
        } else if (b2) {
            point_add(&sum, &sum, &q);
        }
    }

    u256_t vx, vy;
    if (point_to_affine(&sum, &vx, &vy) != 0) return 0;
    if (u256_cmp(&vx, &P256_N) >= 0) {
        u256_sub(&vx, &vx, &P256_N);
    }
    return u256_cmp(&vx, &r) == 0 ? 1 : 0;
}
