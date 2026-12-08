#include "../main/auth_state_machine.h"
#include "../protocol/cbor_min.h"
#include "../protocol/serial_frame.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    /* 1. Serial frame roundtrip + CRC failure detection */
    uint8_t payload[] = { 0xA1, 0x01, 0x01 };
    uint8_t frame_bytes[128];
    size_t flen = 0;
    assert(btp3_encode_frame(BTP3_MSG_DISCOVER_REQ, 42u, payload, sizeof(payload),
                             frame_bytes, sizeof(frame_bytes), &flen) == 0);
    btp3_serial_frame_t decoded;
    assert(btp3_decode_frame(frame_bytes, flen, &decoded) == 0);
    assert(decoded.msg_type == BTP3_MSG_DISCOVER_REQ);
    assert(decoded.request_id == 42u);
    assert(decoded.payload_len == sizeof(payload));

    /* Corrupt a payload byte -> CRC32 must reject */
    frame_bytes[BTP3_FRAME_HEADER_SIZE] ^= 0xFFu;
    assert(btp3_decode_frame(frame_bytes, flen, &decoded) != 0);

    /* Oversized payload must be rejected */
    assert(btp3_encode_frame(BTP3_MSG_DISCOVER_REQ, 1u, payload, BTP3_MAX_PAYLOAD_LEN + 1u,
                             frame_bytes, sizeof(frame_bytes), &flen) != 0);

    /* 2. State machine DISCOVER & GET_INFO */
    btp3_auth_init("cred_test_unit_01");
    uint8_t req_p[16];
    btp3_cbor_writer_t w;
    btp3_cbor_writer_init(&w, req_p, sizeof(req_p));
    btp3_cbor_write_map_header(&w, 1);
    btp3_cbor_write_uint(&w, 1);
    btp3_cbor_write_uint(&w, 1);

    btp3_serial_frame_t req = { .version = 1, .msg_type = BTP3_MSG_DISCOVER_REQ, .request_id = 7, .payload_len = (uint16_t)w.len };
    memcpy(req.payload, req_p, w.len);
    uint8_t resp_raw[512];
    size_t resp_len = 0;
    assert(btp3_auth_handle_frame(&req, resp_raw, sizeof(resp_raw), &resp_len) == 0);
    btp3_serial_frame_t resp_frame;
    assert(btp3_decode_frame(resp_raw, resp_len, &resp_frame) == 0);
    assert(resp_frame.msg_type == BTP3_MSG_DISCOVER_RESP);
    assert(resp_frame.request_id == 7);

    /* 3. Trailing CBOR bytes on PAIR_BEGIN_REQ must return ERROR_RESP */
    btp3_cbor_writer_init(&w, req_p, sizeof(req_p));
    btp3_cbor_write_map_header(&w, 1);
    btp3_cbor_write_uint(&w, 1);
    btp3_cbor_write_text(&w, "h1");
    req_p[w.len] = 0x00; /* trailing byte */
    btp3_serial_frame_t pair_req = {
        .version = 1,
        .msg_type = BTP3_MSG_PAIR_BEGIN_REQ,
        .request_id = 8,
        .payload_len = (uint16_t)(w.len + 1u)
    };
    memcpy(pair_req.payload, req_p, pair_req.payload_len);
    assert(btp3_auth_handle_frame(&pair_req, resp_raw, sizeof(resp_raw), &resp_len) == 0);
    assert(btp3_decode_frame(resp_raw, resp_len, &resp_frame) == 0);
    assert(resp_frame.msg_type == BTP3_MSG_ERROR_RESP);

    btp3_auth_set_counter(42u);
    assert(btp3_auth_get_counter() == 42u);

    printf("test_protocol: PASS\n");
    return 0;
}
