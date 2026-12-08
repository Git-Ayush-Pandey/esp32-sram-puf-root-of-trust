#ifndef BTP3_SERIAL_FRAME_H
#define BTP3_SERIAL_FRAME_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BTP3_FRAME_MAGIC_0      0x42u
#define BTP3_FRAME_MAGIC_1      0x54u
#define BTP3_FRAME_VERSION      0x01u
#define BTP3_FRAME_HEADER_SIZE  10u
#define BTP3_FRAME_TRAILER_SIZE 4u
#define BTP3_MAX_PAYLOAD_LEN    2048u

typedef enum {
    BTP3_MSG_GET_INFO_REQ       = 0x01,
    BTP3_MSG_GET_INFO_RESP      = 0x02,
    BTP3_MSG_DISCOVER_REQ       = 0x03,
    BTP3_MSG_DISCOVER_RESP      = 0x04,
    BTP3_MSG_PAIR_BEGIN_REQ     = 0x05,
    BTP3_MSG_PAIR_BEGIN_RESP    = 0x06,
    BTP3_MSG_PAIR_COMMIT_REQ    = 0x07,
    BTP3_MSG_PAIR_COMMIT_RESP   = 0x08,
    BTP3_MSG_AUTH_REQUEST       = 0x09,
    BTP3_MSG_AUTH_RESPONSE      = 0x0A,
    BTP3_MSG_GET_STATUS_REQ     = 0x0B,
    BTP3_MSG_GET_STATUS_RESP    = 0x0C,
    BTP3_MSG_REVOKE_PAIRING_REQ = 0x0D,
    BTP3_MSG_REVOKE_PAIRING_RESP= 0x0E,
    BTP3_MSG_ENROLL_REQ         = 0x0F,
    BTP3_MSG_ENROLL_RESP        = 0x10,
    BTP3_MSG_ERROR_RESP         = 0x7F
} btp3_msg_type_t;

typedef struct {
    uint8_t version;
    uint8_t msg_type;
    uint32_t request_id;
    uint16_t payload_len;
    uint8_t payload[BTP3_MAX_PAYLOAD_LEN];
} btp3_serial_frame_t;

uint32_t btp3_crc32(const uint8_t *data, size_t len);

int btp3_encode_frame(uint8_t msg_type, uint32_t request_id,
                      const uint8_t *payload, uint16_t payload_len,
                      uint8_t *out_buf, size_t out_cap, size_t *out_len);

int btp3_decode_frame(const uint8_t *raw, size_t raw_len, btp3_serial_frame_t *out_frame);

#ifdef __cplusplus
}
#endif

#endif /* BTP3_SERIAL_FRAME_H */
