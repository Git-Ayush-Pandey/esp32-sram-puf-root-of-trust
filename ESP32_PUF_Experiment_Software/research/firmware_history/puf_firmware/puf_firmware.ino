/*
 * ============================================================================
 * ESP32 SRAM-PUF ACQUISITION FIRMWARE
 *
 * Target: ESP32-D0WDQ6 / ESP32 Dev Module (Xtensa Dual-Core 240 MHz)
 * Core: Arduino-ESP32 3.3.11 / ESP-IDF
 *
 * Reserved PUF Regions:
 *   PUF-A: 0x3FFC71F8 - 0x3FFD71F8 (64 KiB)
 *   PUF-B: 0x4008F674 - 0x4009F674 (64 KiB)
 *   PUF-C: 0x3FFB9A20 - 0x3FFBDA20 (16 KiB)
 *   Total: 144 KiB (147,456 bytes)
 *
 * Guaranteed Behavior:
 *   - NEVER writes to or initializes the PUF regions.
 *   - Framed binary transmission with per-chunk IEEE 802.3 CRC32 verification.
 *   - Precise acquisition timing and boot tracking via RTC memory.
 * ============================================================================
 */

#include <Arduino.h>
#include <esp_system.h>
#include <esp_sleep.h>
#include <esp_mac.h>
#include "puf_config.h"

// ----------------------------------------------------------------------------
// RTC PERSISTENT VARIABLES (Preserved across deep sleep and software resets)
// ----------------------------------------------------------------------------
RTC_DATA_ATTR static uint32_t rtc_boot_count = 0;
RTC_DATA_ATTR static uint32_t rtc_sleep_count = 0;
RTC_DATA_ATTR static uint32_t rtc_magic_marker = 0;

#define RTC_MAGIC_VALID 0x50554631 // "PUF1"

// ----------------------------------------------------------------------------
// TIMING & HARDWARE STATE
// ----------------------------------------------------------------------------
static uint32_t boot_time_us = 0;
static uint32_t init_time_us = 0;
static esp_reset_reason_t reset_reason = ESP_RST_UNKNOWN;
static uint8_t mac_address[6] = {0};
static char mac_str[18] = {0};

// ----------------------------------------------------------------------------
// CRC32 IMPLEMENTATION (IEEE 802.3 Standard, polynomial 0xEDB88320)
// ----------------------------------------------------------------------------
static uint32_t crc32_table[256];
static bool crc32_initialized = false;

static void init_crc32_table()
{
    if (crc32_initialized) return;
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t c = i;
        for (int j = 0; j < 8; j++) {
            c = (c & 1) ? (0xEDB88320L ^ (c >> 1)) : (c >> 1);
        }
        crc32_table[i] = c;
    }
    crc32_initialized = true;
}

static uint32_t calculate_crc32(const uint8_t *data, size_t length, uint32_t seed = 0xFFFFFFFFUL)
{
    uint32_t crc = seed;
    for (size_t i = 0; i < length; i++) {
        crc = crc32_table[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
    }
    return crc;
}

// ----------------------------------------------------------------------------
// RESET REASON TO STRING HELPER
// ----------------------------------------------------------------------------
static const char* reset_reason_str(esp_reset_reason_t r)
{
    switch (r) {
        case ESP_RST_POWERON:   return "POWERON";
        case ESP_RST_EXT:       return "EXTERNAL";
        case ESP_RST_SW:        return "SOFTWARE";
        case ESP_RST_PANIC:     return "PANIC";
        case ESP_RST_INT_WDT:   return "INT_WDT";
        case ESP_RST_TASK_WDT:  return "TASK_WDT";
        case ESP_RST_WDT:       return "WDT";
        case ESP_RST_DEEPSLEEP: return "DEEPSLEEP";
        case ESP_RST_BROWNOUT:  return "BROWNOUT";
        case ESP_RST_SDIO:      return "SDIO";
        default:                return "UNKNOWN";
    }
}

// ----------------------------------------------------------------------------
// STREAM A SINGLE PUF REGION IN FRAMED BINARY CHUNKS
// ----------------------------------------------------------------------------
static void stream_puf_region(uint8_t region_id, uintptr_t start_addr, size_t total_size)
{
    uint32_t read_start_us = micros();
    uint16_t total_chunks = (total_size + PUF_CHUNK_SIZE - 1) / PUF_CHUNK_SIZE;
    uint32_t overall_crc = 0xFFFFFFFFUL;

    volatile const uint8_t *puf_ptr = reinterpret_cast<volatile const uint8_t*>(start_addr);

    // 1. Send Header Frame
    PufPacketHeader hdr;
    hdr.sync[0] = PUF_SYNC_WORD_0;
    hdr.sync[1] = PUF_SYNC_WORD_1;
    hdr.sync[2] = PUF_SYNC_WORD_2;
    hdr.sync[3] = PUF_SYNC_WORD_3;
    hdr.pkt_type = PKT_TYPE_HEADER;
    hdr.region_id = region_id;
    hdr.chunk_index = 0;
    hdr.total_chunks = total_chunks;
    hdr.payload_len = 0;

    Serial.write(reinterpret_cast<const uint8_t*>(&hdr), sizeof(hdr));

    // 2. Stream Data Frames
    for (uint16_t chunk = 0; chunk < total_chunks; chunk++) {
        size_t offset = (size_t)chunk * PUF_CHUNK_SIZE;
        size_t len = total_size - offset;
        if (len > PUF_CHUNK_SIZE) len = PUF_CHUNK_SIZE;

        hdr.pkt_type = PKT_TYPE_DATA;
        hdr.chunk_index = chunk;
        hdr.payload_len = (uint16_t)len;

        // Calculate chunk CRC32
        const uint8_t *chunk_data = const_cast<const uint8_t*>(reinterpret_cast<volatile const uint8_t*>(start_addr + offset));
        uint32_t chunk_crc = calculate_crc32(chunk_data, len, 0xFFFFFFFFUL) ^ 0xFFFFFFFFUL;
        overall_crc = calculate_crc32(chunk_data, len, overall_crc);

        // Write header
        Serial.write(reinterpret_cast<const uint8_t*>(&hdr), sizeof(hdr));
        // Write payload
        Serial.write(chunk_data, len);
        // Write chunk CRC
        Serial.write(reinterpret_cast<const uint8_t*>(&chunk_crc), sizeof(chunk_crc));
    }

    overall_crc ^= 0xFFFFFFFFUL;
    uint32_t read_duration_us = micros() - read_start_us;

    // 3. Send Footer Frame
    hdr.pkt_type = PKT_TYPE_FOOTER;
    hdr.chunk_index = total_chunks;
    hdr.payload_len = sizeof(PufStreamSummary);

    PufStreamSummary summary;
    summary.total_bytes = total_size;
    summary.crc32_total = overall_crc;
    summary.duration_us = read_duration_us;

    Serial.write(reinterpret_cast<const uint8_t*>(&hdr), sizeof(hdr));
    Serial.write(reinterpret_cast<const uint8_t*>(&summary), sizeof(summary));

    uint32_t footer_crc = calculate_crc32(reinterpret_cast<const uint8_t*>(&summary), sizeof(summary), 0xFFFFFFFFUL) ^ 0xFFFFFFFFUL;
    Serial.write(reinterpret_cast<const uint8_t*>(&footer_crc), sizeof(footer_crc));

    Serial.flush();
}

// ----------------------------------------------------------------------------
// STREAM ALL RESERVED REGIONS (PUF-A, PUF-B, PUF-C)
// ----------------------------------------------------------------------------
static void stream_all_puf_regions()
{
    Serial.println("PUF_STREAM_BEGIN");
    Serial.flush();

    stream_puf_region(PUF_REGION_ID_A, PUF_A_START, PUF_A_SIZE);
    stream_puf_region(PUF_REGION_ID_B, PUF_B_START, PUF_B_SIZE);
    stream_puf_region(PUF_REGION_ID_C, PUF_C_START, PUF_C_SIZE);

    Serial.println("\nPUF_STREAM_COMPLETE");
    Serial.flush();
}

// ----------------------------------------------------------------------------
// PRINT HARDWARE INFO & STATE IN JSON
// ----------------------------------------------------------------------------
static void print_info_json()
{
    Serial.print("JSON_INFO:{");
    Serial.printf("\"firmware_version\":\"%s\",", PUF_FIRMWARE_VERSION);
    Serial.printf("\"experiment_name\":\"%s\",", PUF_EXPERIMENT_NAME);
    Serial.printf("\"chip_model\":\"%s\",", ESP.getChipModel());
    Serial.printf("\"chip_revision\":%d,", ESP.getChipRevision());
    Serial.printf("\"cpu_freq_mhz\":%lu,", (unsigned long)ESP.getCpuFreqMHz());
    Serial.printf("\"mac_address\":\"%s\",", mac_str);
    Serial.printf("\"reset_reason\":\"%s\",", reset_reason_str(reset_reason));
    Serial.printf("\"boot_count\":%lu,", (unsigned long)rtc_boot_count);
    Serial.printf("\"sleep_count\":%lu,", (unsigned long)rtc_sleep_count);
    Serial.printf("\"boot_time_us\":%lu,", (unsigned long)boot_time_us);
    Serial.printf("\"init_time_us\":%lu,", (unsigned long)init_time_us);
    Serial.printf("\"regions\":{");
    Serial.printf("\"A\":{\"start\":\"0x%08lX\",\"end\":\"0x%08lX\",\"size\":%lu},", (unsigned long)PUF_A_START, (unsigned long)PUF_A_END, (unsigned long)PUF_A_SIZE);
    Serial.printf("\"B\":{\"start\":\"0x%08lX\",\"end\":\"0x%08lX\",\"size\":%lu},", (unsigned long)PUF_B_START, (unsigned long)PUF_B_END, (unsigned long)PUF_B_SIZE);
    Serial.printf("\"C\":{\"start\":\"0x%08lX\",\"end\":\"0x%08lX\",\"size\":%lu}", (unsigned long)PUF_C_START, (unsigned long)PUF_C_END, (unsigned long)PUF_C_SIZE);
    Serial.printf("},");
    Serial.printf("\"total_puf_bytes\":%lu", (unsigned long)PUF_TOTAL_SIZE);
    Serial.println("}");
    Serial.flush();
}

// ----------------------------------------------------------------------------
// PROCESS SERIAL INCOMING COMMANDS
// ----------------------------------------------------------------------------
static void process_serial_command(const String &cmd)
{
    String c = cmd;
    c.trim();
    c.toUpperCase();

    if (c == "INFO") {
        print_info_json();
    }
    else if (c == "READ" || c == "READ_ALL") {
        stream_all_puf_regions();
    }
    else if (c == "READ_A") {
        Serial.println("PUF_STREAM_BEGIN");
        stream_puf_region(PUF_REGION_ID_A, PUF_A_START, PUF_A_SIZE);
        Serial.println("\nPUF_STREAM_COMPLETE");
    }
    else if (c == "READ_B") {
        Serial.println("PUF_STREAM_BEGIN");
        stream_puf_region(PUF_REGION_ID_B, PUF_B_START, PUF_B_SIZE);
        Serial.println("\nPUF_STREAM_COMPLETE");
    }
    else if (c == "READ_C") {
        Serial.println("PUF_STREAM_BEGIN");
        stream_puf_region(PUF_REGION_ID_C, PUF_C_START, PUF_C_SIZE);
        Serial.println("\nPUF_STREAM_COMPLETE");
    }
    else if (c.startsWith("DEEP_SLEEP")) {
        // Syntax: DEEP_SLEEP [seconds]
        uint32_t sleep_sec = 5;
        int space_idx = c.indexOf(' ');
        if (space_idx > 0) {
            long val = c.substring(space_idx + 1).toInt();
            if (val > 0) sleep_sec = (uint32_t)val;
        }

        rtc_sleep_count++;
        Serial.printf("ENTERING_DEEP_SLEEP:%lu\n", (unsigned long)sleep_sec);
        Serial.flush();
        delay(50);

        esp_sleep_enable_timer_wakeup((uint64_t)sleep_sec * 1000000ULL);
        esp_deep_sleep_start();
    }
    else if (c == "RESTART" || c == "REBOOT") {
        Serial.println("RESTARTING");
        Serial.flush();
        delay(100);
        esp_restart();
    }
    else if (c == "PING") {
        Serial.println("PONG");
        Serial.flush();
    }
    else if (c == "STATUS") {
        Serial.printf("STATUS:READY,BOOTS=%lu,SLEEPS=%lu,RESET=%s\n",
                      (unsigned long)rtc_boot_count,
                      (unsigned long)rtc_sleep_count,
                      reset_reason_str(reset_reason));
        Serial.flush();
    }
    else if (c.length() > 0) {
        Serial.printf("UNKNOWN_COMMAND:%s\n", c.c_str());
        Serial.flush();
    }
}

// ----------------------------------------------------------------------------
// SETUP
// ----------------------------------------------------------------------------
void setup()
{
    boot_time_us = micros();

    // Track RTC variables
    if (rtc_magic_marker != RTC_MAGIC_VALID) {
        rtc_magic_marker = RTC_MAGIC_VALID;
        rtc_boot_count = 1;
        rtc_sleep_count = 0;
    } else {
        rtc_boot_count++;
    }

    reset_reason = esp_reset_reason();

    // Read MAC address
    esp_read_mac(mac_address, ESP_MAC_WIFI_STA);
    snprintf(mac_str, sizeof(mac_str), "%02X:%02X:%02X:%02X:%02X:%02X",
             mac_address[0], mac_address[1], mac_address[2],
             mac_address[3], mac_address[4], mac_address[5]);

    init_crc32_table();

    // Initialize UART at 115200 baud
    Serial.begin(115200);
    delay(100);

    init_time_us = micros();

    // Signal READY to host PC
    Serial.println();
    Serial.println("=== ESP32 SRAM-PUF EXPERIMENT PLATFORM ===");
    Serial.printf("DEVICE_MAC: %s\n", mac_str);
    Serial.printf("RESET_REASON: %s\n", reset_reason_str(reset_reason));
    Serial.printf("BOOT_COUNT: %lu | SLEEP_COUNT: %lu\n", (unsigned long)rtc_boot_count, (unsigned long)rtc_sleep_count);
    print_info_json();
    Serial.println("READY");
    Serial.flush();
}

// ----------------------------------------------------------------------------
// MAIN LOOP
// ----------------------------------------------------------------------------
void loop()
{
    if (Serial.available() > 0) {
        String command = Serial.readStringUntil('\n');
        process_serial_command(command);
    }
    delay(2);
}
