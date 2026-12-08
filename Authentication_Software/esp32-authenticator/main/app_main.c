/* ESP-IDF entry point for ESP32-D0WDQ6 SRAM-PUF Authenticator */
#include "auth_state_machine.h"
#include "firmware_config.h"
#include "../puf/puf.h"
#include "../protocol/serial_frame.h"

#if defined(ESP_PLATFORM) && !defined(ARDUINO_ARCH_ESP32)
#include "driver/uart.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

static const char *TAG = "btp3_esp32";

void app_main(void) {
    /* Note: btp3_puf_early_capture_init() already executed via constructor before app_main */
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    btp3_auth_init("cred_esp32_unprovisioned");
    btp3_auth_load_persisted();

    const uart_config_t uart_cfg = {
        .baud_rate = BTP3_UART_BAUD,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
    };
    ESP_ERROR_CHECK(uart_param_config(UART_NUM_0, &uart_cfg));
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 4096, 4096, 0, NULL, 0));
    ESP_LOGI(TAG, "ESP32 PUF authenticator ready (fw=%s)", BTP3_FIRMWARE_VERSION);

    uint8_t rx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];
    uint8_t tx_buf[BTP3_FRAME_HEADER_SIZE + BTP3_MAX_PAYLOAD_LEN + BTP3_FRAME_TRAILER_SIZE];

    while (1) {
        uint8_t b = 0;
        int synced = 0;
        while (!synced) {
            if (uart_read_bytes(UART_NUM_0, &b, 1, pdMS_TO_TICKS(100)) != 1) continue;
            while (b == BTP3_FRAME_MAGIC_0) {
                if (uart_read_bytes(UART_NUM_0, &b, 1, pdMS_TO_TICKS(100)) != 1) break;
                if (b == BTP3_FRAME_MAGIC_1) {
                    synced = 1;
                    break;
                }
            }
        }

        rx_buf[0] = BTP3_FRAME_MAGIC_0;
        rx_buf[1] = BTP3_FRAME_MAGIC_1;
        if (uart_read_bytes(UART_NUM_0, rx_buf + 2, BTP3_FRAME_HEADER_SIZE - 2, pdMS_TO_TICKS(200)) != (int)(BTP3_FRAME_HEADER_SIZE - 2)) {
            continue;
        }
        uint16_t plen = (uint16_t)(((uint16_t)rx_buf[8] << 8) | rx_buf[9]);
        if (plen > BTP3_MAX_PAYLOAD_LEN) continue;

        int need = (int)(plen + BTP3_FRAME_TRAILER_SIZE);
        if (uart_read_bytes(UART_NUM_0, rx_buf + BTP3_FRAME_HEADER_SIZE, need, pdMS_TO_TICKS(500)) != need) {
            continue;
        }

        btp3_serial_frame_t frame;
        if (btp3_decode_frame(rx_buf, BTP3_FRAME_HEADER_SIZE + (size_t)need, &frame) != 0) continue;

        size_t tx_len = 0;
        if (btp3_auth_handle_frame(&frame, tx_buf, sizeof(tx_buf), &tx_len) == 0) {
            uart_write_bytes(UART_NUM_0, (const char *)tx_buf, tx_len);
        }
    }
}
#endif
