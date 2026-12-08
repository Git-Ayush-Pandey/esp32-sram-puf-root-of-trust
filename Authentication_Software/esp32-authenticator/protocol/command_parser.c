#include "serial_frame.h"
#include "cbor_min.h"
#include "message_schema.h"
#include "../main/auth_state_machine.h"

int btp3_dispatch_frame(const btp3_serial_frame_t *req,
                        uint8_t *resp_buf, size_t resp_cap, size_t *resp_len) {
    return btp3_auth_handle_frame(req, resp_buf, resp_cap, resp_len);
}
