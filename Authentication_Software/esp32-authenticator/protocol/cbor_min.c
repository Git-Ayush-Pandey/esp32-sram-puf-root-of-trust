#include "cbor_min.h"
#include <string.h>

void btp3_cbor_writer_init(btp3_cbor_writer_t *w, uint8_t *buf, size_t cap) {
    w->buf = buf;
    w->cap = cap;
    w->len = 0;
}

static int write_byte(btp3_cbor_writer_t *w, uint8_t b) {
    if (w->len >= w->cap) return -1;
    w->buf[w->len++] = b;
    return 0;
}

static int write_head(btp3_cbor_writer_t *w, uint8_t major, uint64_t val) {
    uint8_t p = (uint8_t)(major << 5);
    if (val < 24u) {
        return write_byte(w, (uint8_t)(p | (uint8_t)val));
    }
    if (val <= 0xFFu) {
        if (write_byte(w, (uint8_t)(p | 24u)) != 0) return -1;
        return write_byte(w, (uint8_t)val);
    }
    if (val <= 0xFFFFu) {
        if (write_byte(w, (uint8_t)(p | 25u)) != 0) return -1;
        if (write_byte(w, (uint8_t)(val >> 8)) != 0) return -1;
        return write_byte(w, (uint8_t)val);
    }
    if (val <= 0xFFFFFFFFu) {
        if (write_byte(w, (uint8_t)(p | 26u)) != 0) return -1;
        for (int i = 3; i >= 0; i--) {
            if (write_byte(w, (uint8_t)(val >> (i * 8))) != 0) return -1;
        }
        return 0;
    }
    if (write_byte(w, (uint8_t)(p | 27u)) != 0) return -1;
    for (int i = 7; i >= 0; i--) {
        if (write_byte(w, (uint8_t)(val >> (i * 8))) != 0) return -1;
    }
    return 0;
}

int btp3_cbor_write_map_header(btp3_cbor_writer_t *w, size_t count) {
    return write_head(w, 5u, (uint64_t)count);
}

int btp3_cbor_write_array_header(btp3_cbor_writer_t *w, size_t count) {
    return write_head(w, 4u, (uint64_t)count);
}

int btp3_cbor_write_uint(btp3_cbor_writer_t *w, uint64_t val) {
    return write_head(w, 0u, val);
}

int btp3_cbor_write_bool(btp3_cbor_writer_t *w, int val) {
    return write_byte(w, val ? 0xF5u : 0xF4u);
}

int btp3_cbor_write_bytes(btp3_cbor_writer_t *w, const uint8_t *data, size_t len) {
    if (len > 0 && !data) return -1;
    if (write_head(w, 2u, (uint64_t)len) != 0) return -1;
    if (len > w->cap - w->len) return -1;
    if (len > 0) {
        memcpy(w->buf + w->len, data, len);
        w->len += len;
    }
    return 0;
}

int btp3_cbor_write_text(btp3_cbor_writer_t *w, const char *str) {
    size_t len = str ? strlen(str) : 0;
    if (write_head(w, 3u, (uint64_t)len) != 0) return -1;
    if (len > w->cap - w->len) return -1;
    if (len > 0) {
        memcpy(w->buf + w->len, str, len);
        w->len += len;
    }
    return 0;
}

void btp3_cbor_reader_init(btp3_cbor_reader_t *r, const uint8_t *buf, size_t len) {
    r->buf = buf;
    r->len = len;
    r->pos = 0;
}

static int read_head(btp3_cbor_reader_t *r, uint8_t *major_out, uint64_t *val_out) {
    if (r->pos >= r->len) return -1;
    uint8_t init = r->buf[r->pos++];
    *major_out = (uint8_t)(init >> 5);
    uint8_t ai = (uint8_t)(init & 0x1Fu);
    if (ai < 24u) {
        *val_out = ai;
        return 0;
    }
    if (ai == 24u) {
        if (r->pos + 1 > r->len) return -1;
        uint64_t v = r->buf[r->pos++];
        if (v < 24u) return -1;
        *val_out = v;
        return 0;
    }
    if (ai == 25u) {
        if (r->pos + 2 > r->len) return -1;
        uint64_t v = ((uint64_t)r->buf[r->pos] << 8) | r->buf[r->pos + 1];
        r->pos += 2;
        if (v <= 0xFFu) return -1;
        *val_out = v;
        return 0;
    }
    if (ai == 26u) {
        if (r->pos + 4 > r->len) return -1;
        uint64_t v = ((uint64_t)r->buf[r->pos] << 24) | ((uint64_t)r->buf[r->pos + 1] << 16) |
                     ((uint64_t)r->buf[r->pos + 2] << 8) | (uint64_t)r->buf[r->pos + 3];
        r->pos += 4;
        if (v <= 0xFFFFu) return -1;
        *val_out = v;
        return 0;
    }
    if (ai == 27u) {
        if (r->pos + 8 > r->len) return -1;
        uint64_t v = 0;
        for (int i = 0; i < 8; i++) v = (v << 8) | r->buf[r->pos + (size_t)i];
        r->pos += 8;
        if (v <= 0xFFFFFFFFu) return -1;
        *val_out = v;
        return 0;
    }
    return -1;
}

int btp3_cbor_read_map_header(btp3_cbor_reader_t *r, size_t *count_out) {
    uint8_t maj = 0;
    uint64_t val = 0;
    if (read_head(r, &maj, &val) != 0 || maj != 5u || val > 128u) return -1;
    *count_out = (size_t)val;
    return 0;
}

int btp3_cbor_read_uint(btp3_cbor_reader_t *r, uint64_t *val_out) {
    uint8_t maj = 0;
    if (read_head(r, &maj, val_out) != 0 || maj != 0u) return -1;
    return 0;
}

int btp3_cbor_read_bool(btp3_cbor_reader_t *r, int *val_out) {
    if (r->pos >= r->len || !val_out) return -1;
    uint8_t b = r->buf[r->pos++];
    if (b == 0xF4u) {
        *val_out = 0;
        return 0;
    }
    if (b == 0xF5u) {
        *val_out = 1;
        return 0;
    }
    return -1;
}

int btp3_cbor_read_bytes(btp3_cbor_reader_t *r, const uint8_t **ptr_out, size_t *len_out) {
    uint8_t maj = 0;
    uint64_t l = 0;
    if (read_head(r, &maj, &l) != 0 || maj != 2u) return -1;
    if (l > r->len - r->pos) return -1;
    *ptr_out = r->buf + r->pos;
    *len_out = (size_t)l;
    r->pos += (size_t)l;
    return 0;
}

int btp3_cbor_read_text(btp3_cbor_reader_t *r, char *out_str, size_t out_cap) {
    uint8_t maj = 0;
    uint64_t l = 0;
    if (read_head(r, &maj, &l) != 0 || maj != 3u) return -1;
    if (l > r->len - r->pos || l + 1 > out_cap) return -1;
    if (l > 0) memcpy(out_str, r->buf + r->pos, (size_t)l);
    out_str[l] = '\0';
    r->pos += (size_t)l;
    return 0;
}
