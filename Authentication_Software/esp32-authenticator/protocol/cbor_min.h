#ifndef BTP3_CBOR_MIN_H
#define BTP3_CBOR_MIN_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t *buf;
    size_t cap;
    size_t len;
} btp3_cbor_writer_t;

typedef struct {
    const uint8_t *buf;
    size_t len;
    size_t pos;
} btp3_cbor_reader_t;

void btp3_cbor_writer_init(btp3_cbor_writer_t *w, uint8_t *buf, size_t cap);
int btp3_cbor_write_map_header(btp3_cbor_writer_t *w, size_t count);
int btp3_cbor_write_array_header(btp3_cbor_writer_t *w, size_t count);
int btp3_cbor_write_uint(btp3_cbor_writer_t *w, uint64_t val);
int btp3_cbor_write_bool(btp3_cbor_writer_t *w, int val);
int btp3_cbor_write_bytes(btp3_cbor_writer_t *w, const uint8_t *data, size_t len);
int btp3_cbor_write_text(btp3_cbor_writer_t *w, const char *str);

void btp3_cbor_reader_init(btp3_cbor_reader_t *r, const uint8_t *buf, size_t len);
int btp3_cbor_read_map_header(btp3_cbor_reader_t *r, size_t *count_out);
int btp3_cbor_read_uint(btp3_cbor_reader_t *r, uint64_t *val_out);
int btp3_cbor_read_bool(btp3_cbor_reader_t *r, int *val_out);
int btp3_cbor_read_bytes(btp3_cbor_reader_t *r, const uint8_t **ptr_out, size_t *len_out);
int btp3_cbor_read_text(btp3_cbor_reader_t *r, char *out_str, size_t out_cap);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_CBOR_MIN_H */
