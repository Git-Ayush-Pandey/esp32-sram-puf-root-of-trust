#ifndef BTP3_FIRMWARE_CONFIG_H
#define BTP3_FIRMWARE_CONFIG_H

#define BTP3_FIRMWARE_VERSION "0.1.0"
#define BTP3_CHIP_MODEL       "ESP32-D0WDQ6"
#define BTP3_PROTOCOL_VERSION 1u
#define BTP3_UART_BAUD        115200
#define BTP3_NONCE_CACHE_SIZE 16

/* Production build flag: raw SRAM / key extraction commands MUST remain disabled */
#ifndef BTP3_PRODUCTION_BUILD
#define BTP3_PRODUCTION_BUILD 1
#endif

#endif /* BTP3_FIRMWARE_CONFIG_H */
