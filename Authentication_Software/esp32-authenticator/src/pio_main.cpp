#include <Arduino.h>
#include "nvs_flash.h"

extern "C" {
#include "auth_state_machine.h"
#include "firmware_config.h"
#include "puf.h"
#include "serial_frame.h"
}

static uint8_t s_rx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];
static uint8_t s_tx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];

static bool read_exact_serial(uint8_t *dst, size_t n, uint32_t timeout_ms) {
    size_t got = 0;
    uint32_t start = millis();
    while (got < n) {
        int avail = Serial.available();
        if (avail > 0) {
            int c = Serial.read();
            if (c >= 0) {
                dst[got++] = static_cast<uint8_t>(c);
                continue;
            }
        }
        if (static_cast<uint32_t>(millis() - start) >= timeout_ms) {
            return false;
        }
        delay(1);
    }
    return true;
}

void setup() {
    btp3_puf_early_capture_init();

    Serial.setRxBufferSize(4096);
    Serial.begin(BTP3_UART_BAUD);
    Serial.setDebugOutput(false);

    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }

    btp3_auth_init("cred_esp32_unprovisioned");
    btp3_auth_load_persisted();
}

void loop() {
    uint8_t b = 0;
    bool synced = false;
    while (!synced) {
        if (!read_exact_serial(&b, 1, 100)) {
            return;
        }
        while (b == BTP3_FRAME_MAGIC_0) {
            if (!read_exact_serial(&b, 1, 200)) {
                return;
            }
            if (b == BTP3_FRAME_MAGIC_1) {
                synced = true;
                break;
            }
        }
    }

    s_rx_buf[0] = BTP3_FRAME_MAGIC_0;
    s_rx_buf[1] = BTP3_FRAME_MAGIC_1;
    if (!read_exact_serial(s_rx_buf + 2, BTP3_FRAME_HEADER_SIZE - 2, 500)) {
        return;
    }

    uint16_t plen = static_cast<uint16_t>((static_cast<uint16_t>(s_rx_buf[8]) << 8) | s_rx_buf[9]);
    if (plen > BTP3_MAX_PAYLOAD_LEN) {
        return;
    }

    size_t need = static_cast<size_t>(plen) + BTP3_FRAME_TRAILER_SIZE;
    if (!read_exact_serial(s_rx_buf + BTP3_FRAME_HEADER_SIZE, need, 1500)) {
        return;
    }

    btp3_serial_frame_t frame;
    if (btp3_decode_frame(s_rx_buf, BTP3_FRAME_HEADER_SIZE + need, &frame) != 0) {
        return;
    }

    size_t tx_len = 0;
    if (btp3_auth_handle_frame(&frame, s_tx_buf, sizeof(s_tx_buf), &tx_len) == 0 && tx_len > 0) {
        Serial.write(s_tx_buf, tx_len);
        Serial.flush();
    }
}
