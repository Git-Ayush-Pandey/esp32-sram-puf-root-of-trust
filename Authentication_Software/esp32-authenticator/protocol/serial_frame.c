#include "serial_frame.h"
#include <string.h>

uint32_t btp3_crc32(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint32_t)data[i];
        for (int b = 0; b < 8; b++) {
            uint32_t mask = (uint32_t)(-(int32_t)(crc & 1u));
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

int btp3_encode_frame(uint8_t msg_type, uint32_t request_id,
                      const uint8_t *payload, uint16_t payload_len,
                      uint8_t *out_buf, size_t out_cap, size_t *out_len) {
    if (!out_buf || !out_len || payload_len > BTP3_MAX_PAYLOAD_LEN) return -1;
    size_t total = BTP3_FRAME_HEADER_SIZE + (size_t)payload_len + BTP3_FRAME_TRAILER_SIZE;
    if (out_cap < total) return -1;

    out_buf[0] = BTP3_FRAME_MAGIC_0;
    out_buf[1] = BTP3_FRAME_MAGIC_1;
    out_buf[2] = BTP3_FRAME_VERSION;
    out_buf[3] = msg_type;
    out_buf[4] = (uint8_t)(request_id >> 24);
    out_buf[5] = (uint8_t)(request_id >> 16);
    out_buf[6] = (uint8_t)(request_id >> 8);
    out_buf[7] = (uint8_t)(request_id);
    out_buf[8] = (uint8_t)(payload_len >> 8);
    out_buf[9] = (uint8_t)(payload_len);

    if (payload_len > 0 && payload) {
        memcpy(out_buf + BTP3_FRAME_HEADER_SIZE, payload, payload_len);
    }

    uint32_t crc = btp3_crc32(out_buf + 2, 8u + (size_t)payload_len);
    size_t off = BTP3_FRAME_HEADER_SIZE + (size_t)payload_len;
    out_buf[off + 0] = (uint8_t)(crc >> 24);
    out_buf[off + 1] = (uint8_t)(crc >> 16);
    out_buf[off + 2] = (uint8_t)(crc >> 8);
    out_buf[off + 3] = (uint8_t)(crc);

    *out_len = total;
    return 0;
}

int btp3_decode_frame(const uint8_t *raw, size_t raw_len, btp3_serial_frame_t *out_frame) {
    if (!raw || !out_frame || raw_len < BTP3_FRAME_HEADER_SIZE + BTP3_FRAME_TRAILER_SIZE) return -1;
    if (raw[0] != BTP3_FRAME_MAGIC_0 || raw[1] != BTP3_FRAME_MAGIC_1) return -1;

    uint8_t ver = raw[2];
    if (ver != BTP3_FRAME_VERSION) return -1;

    uint8_t msg_type = raw[3];
    uint32_t req_id = ((uint32_t)raw[4] << 24) | ((uint32_t)raw[5] << 16) |
                      ((uint32_t)raw[6] << 8)  | ((uint32_t)raw[7]);
    uint16_t plen = (uint16_t)(((uint16_t)raw[8] << 8) | (uint16_t)raw[9]);
    if (plen > BTP3_MAX_PAYLOAD_LEN) return -1;
    if (raw_len != BTP3_FRAME_HEADER_SIZE + (size_t)plen + BTP3_FRAME_TRAILER_SIZE) return -1;

    uint32_t crc_actual = btp3_crc32(raw + 2, 8u + (size_t)plen);
    size_t off = BTP3_FRAME_HEADER_SIZE + (size_t)plen;
    uint32_t crc_expected = ((uint32_t)raw[off + 0] << 24) | ((uint32_t)raw[off + 1] << 16) |
                            ((uint32_t)raw[off + 2] << 8)  | ((uint32_t)raw[off + 3]);
    if (crc_actual != crc_expected) return -1;

    out_frame->version = ver;
    out_frame->msg_type = msg_type;
    out_frame->request_id = req_id;
    out_frame->payload_len = plen;
    if (plen > 0) {
        memcpy(out_frame->payload, raw + BTP3_FRAME_HEADER_SIZE, plen);
    }
    return 0;
}
