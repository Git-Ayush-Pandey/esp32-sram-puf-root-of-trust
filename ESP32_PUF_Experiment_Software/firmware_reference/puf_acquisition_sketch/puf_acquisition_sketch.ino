/*
 * ESP32 SRAM-PUF physical acquisition firmware
 * MEMORY-SAFE ACQUISITION BUILD — Memory Map Revision v2.3
 *
 * Frozen PUF regions (v2.3):
 *   A: 0x3FFC71F8 - 0x3FFDB1F8  (80 KiB, DRAM)
 *   C: 0x3FFB9A20 - 0x3FFBDA20  (16 KiB, DRAM)
 *
 *   TOTAL: 96 KiB
 *
 * IMPORTANT:
 *   - PUF-A and PUF-C are separate physical memory regions.
 *   - They must not be treated as one contiguous memory span.
 *   - puf_sram_v2.ld must be linked via -Wl,-T flag.
 *   - puf_reservation_v2.cpp must be compiled with this sketch.
 *   - Do NOT use the old puf_sram.ld or puf_config.h.
 *
 * Supported host commands:
 *   INFO      (0x01) - Hardware identification, eFuse MAC, boots, sleep count, reset reason
 *   READY     (0x02) - Boot announcement
 *   PING      (0x03) - Link verification
 *   READ_ALL  (0x11) - 96 KiB SRAM readout (A=80K + C=16K) with CRC32
 *   SLEEP     (0x20) - Official ESP-IDF deep sleep with timer wakeup
 *   RESET     (0x21) - Software restart via ESP.restart()
 */

#include <Arduino.h>
#include "puf_config_v2.h"

static const uint8_t MSG_INFO     = 0x01;
static const uint8_t MSG_READY    = 0x02;
static const uint8_t MSG_PING     = 0x03;
static const uint8_t MSG_READ_ALL = 0x11;
static const uint8_t MSG_SLEEP    = 0x20;
static const uint8_t MSG_RESET    = 0x21;

static const uint8_t REGION_A   = 0x0A;
static const uint8_t REGION_C   = 0x0C;
static const uint8_t REGION_ALL = 0xFF;

RTC_DATA_ATTR static uint32_t rtc_boot_counter = 0;
RTC_DATA_ATTR static uint32_t rtc_sleep_counter = 0;

struct __attribute__((packed)) HostCommandHeader {
  uint32_t magic;
  uint8_t version;
  uint8_t type;
  uint8_t region;
  uint8_t reserved;
  uint32_t measurement_id;
  uint32_t sequence;
  uint32_t total_chunks;
  uint16_t payload_len;
};
static_assert(sizeof(HostCommandHeader) == 22,
              "HostCommandHeader must be exactly 22 bytes");

static uint32_t crc32_ieee(const uint8_t *data, size_t len) {
  uint32_t crc = 0xFFFFFFFFUL;

  while (len--) {
    crc ^= *data++;

    for (int i = 0; i < 8; ++i) {
      uint32_t mask = -(crc & 1UL);
      crc = (crc >> 1) ^ (0xEDB88320UL & mask);
    }
  }

  return (~crc) & 0xFFFFFFFFUL;
}

static void send_frame(
    uint8_t type,
    uint8_t region,
    uint32_t measurement_id,
    uint32_t sequence,
    uint32_t total_chunks,
    const uint8_t *payload,
    uint16_t payload_len) {

  HostCommandHeader h;
  h.magic = PUF_MAGIC;
  h.version = PUF_PROTOCOL_VERSION;
  h.type = type;
  h.region = region;
  h.reserved = 0;
  h.measurement_id = measurement_id;
  h.sequence = sequence;
  h.total_chunks = total_chunks;
  h.payload_len = payload_len;

  uint8_t header_bytes[sizeof(h)];
  memcpy(header_bytes, &h, sizeof(h));

  uint32_t crc = 0xFFFFFFFFUL;
  for (size_t i = 0; i < sizeof(header_bytes); ++i) {
    crc ^= header_bytes[i];
    for (int b = 0; b < 8; ++b) {
      uint32_t mask = -(crc & 1UL);
      crc = (crc >> 1) ^ (0xEDB88320UL & mask);
    }
  }

  if (payload != nullptr && payload_len > 0) {
    for (size_t i = 0; i < payload_len; ++i) {
      crc ^= payload[i];
      for (int b = 0; b < 8; ++b) {
        uint32_t mask = -(crc & 1UL);
        crc = (crc >> 1) ^ (0xEDB88320UL & mask);
      }
    }
  }

  crc = (~crc) & 0xFFFFFFFFUL;

  Serial.write(header_bytes, sizeof(header_bytes));

  if (payload != nullptr && payload_len > 0) {
    Serial.write(payload, payload_len);
  }

  Serial.write(reinterpret_cast<const uint8_t *>(&crc), sizeof(crc));
  Serial.flush();
}

static void send_ready() {
  send_frame(
      MSG_READY,
      REGION_ALL,
      0,
      0,
      1,
      nullptr,
      0);
}

static void send_info() {

  uint8_t payload[160];
  size_t n = 0;

  const uint64_t mac = ESP.getEfuseMac();

  // 6-byte eFuse MAC
  for (int i = 5; i >= 0; --i) {
    payload[n++] = (uint8_t)((mac >> (8 * i)) & 0xFF);
  }

  // ESP32 silicon revision
  payload[n++] = (uint8_t)ESP.getChipRevision();

  // CPU frequency in MHz
  const uint16_t mhz = (uint16_t)getCpuFrequencyMhz();
  memcpy(payload + n, &mhz, sizeof(mhz));
  n += sizeof(mhz);

  // Number of firmware boots
  memcpy(
      payload + n,
      &rtc_boot_counter,
      sizeof(rtc_boot_counter));
  n += sizeof(rtc_boot_counter);

  // Deep sleep wakeup counter
  memcpy(
      payload + n,
      &rtc_sleep_counter,
      sizeof(rtc_sleep_counter));
  n += sizeof(rtc_sleep_counter);

  // Actual ESP32 reset reason from ESP-IDF
  const uint8_t reset_reason = (uint8_t)esp_reset_reason();
  payload[n++] = reset_reason;

  // Actual ESP32 sleep wakeup cause from ESP-IDF
  const uint8_t wakeup_cause =
      (uint8_t)esp_sleep_get_wakeup_cause();
  payload[n++] = wakeup_cause;

  // Firmware identification string for memory map revision v2.3
  const char *fw =
      "esp32_puf_acquisition_v2.3_96k";

  const uint8_t fw_len = (uint8_t)strlen(fw);

  payload[n++] = fw_len;

  memcpy(payload + n, fw, fw_len);
  n += fw_len;

  /*
   * Memory map region table:
   *
   * A: start + size
   * C: start + size
   *
   * 2 regions x 2 uint32_t values = 16 bytes.
   *
   * PUF-B has been completely removed in v2.3.
   */
  const uint32_t regions[4] = {
      (uint32_t)PUF_A_START,
      (uint32_t)PUF_A_SIZE,

      (uint32_t)PUF_C_START,
      (uint32_t)PUF_C_SIZE,
  };

  memcpy(payload + n, regions, sizeof(regions));
  n += sizeof(regions);

  send_frame(
      MSG_INFO,
      REGION_ALL,
      0,
      0,
      1,
      payload,
      (uint16_t)n);
}
static void send_region(
    uint8_t region_id,
    uintptr_t start,
    size_t size,
    uint32_t measurement_id) {

  const size_t total_chunks =
      (size + PUF_CHUNK_SIZE - 1) / PUF_CHUNK_SIZE;

  alignas(uint32_t) uint8_t buffer[PUF_CHUNK_SIZE];

  for (size_t seq = 0; seq < total_chunks; ++seq) {

    const size_t offset =
        seq * PUF_CHUNK_SIZE;

    const size_t remaining =
        size - offset;

    const uint16_t len =
        (remaining > PUF_CHUNK_SIZE)
            ? PUF_CHUNK_SIZE
            : (uint16_t)remaining;

    /*
     * IMPORTANT:
     * Read-only access to physical memory.
     * No write/memset/initialization of PUF memory.
     *
     * On ESP32 Xtensa LX6, IRAM (0x40080000 - 0x4009FFFF) data bus access
     * strictly requires 32-bit aligned word loads (l32i). Byte loads (l8ui)
     * cause a hardware LoadStoreAlignment exception.
     * All PUF regions (A, C) are 4-byte aligned and PUF_CHUNK_SIZE is a
     * multiple of 4.
     */
    const volatile uint32_t *src32 =
        reinterpret_cast<const volatile uint32_t *>(start + offset);
    uint32_t *dst32 =
        reinterpret_cast<uint32_t *>(buffer);
    const size_t words = len / sizeof(uint32_t);

    for (size_t w = 0; w < words; ++w) {
      dst32[w] = src32[w];
    }

    send_frame(
        MSG_READ_ALL,
        region_id,
        measurement_id,
        (uint32_t)seq,
        (uint32_t)total_chunks,
        buffer,
        len);

    yield();
  }
}

static void send_all(uint32_t measurement_id) {

  send_region(
      REGION_A,
      PUF_A_START,
      PUF_A_SIZE,
      measurement_id);

  send_region(
      REGION_C,
      PUF_C_START,
      PUF_C_SIZE,
      measurement_id);
}
static bool read_exact(
    uint8_t *dst,
    size_t len,
    uint32_t timeout_ms) {

  const uint32_t start = millis();

  size_t got = 0;

  while (got < len) {

    if (Serial.available()) {

      const int c = Serial.read();

      if (c >= 0) {
        dst[got++] = (uint8_t)c;
      }

    } else {

      if ((uint32_t)(millis() - start) > timeout_ms) {
        return false;
      }

      delay(1);
    }
  }

  return true;
}

#include "esp_sleep.h"

static void hardware_deep_sleep(uint32_t sleep_ms) {
  Serial.flush();
  delay(50);

  esp_err_t err = esp_sleep_enable_timer_wakeup(((uint64_t)sleep_ms) * 1000ULL);
  if (err != ESP_OK) {
    return;
  }

  esp_deep_sleep_start();

  while (true) {
    delay(1000);
  }
}

static void process_command() {

  // Synchronize on PUF_MAGIC
  uint32_t magic_window = 0;
  bool found_magic = false;

  while (Serial.available()) {
    const int c = Serial.read();
    if (c < 0) break;
    magic_window = (magic_window >> 8) | (((uint32_t)(uint8_t)c) << 24);
    if (magic_window == PUF_MAGIC) {
      found_magic = true;
      break;
    }
  }

  if (!found_magic) {
    return;
  }

  // Read the remaining 18 bytes of the 22-byte header
  uint8_t rest[18];
  if (!read_exact(rest, sizeof(rest), 2000)) {
    return;
  }

  HostCommandHeader h;
  h.magic = PUF_MAGIC;
  h.version = rest[0];
  h.type = rest[1];
  h.region = rest[2];
  h.reserved = rest[3];
  memcpy(&h.measurement_id, rest + 4, 4);
  memcpy(&h.sequence, rest + 8, 4);
  memcpy(&h.total_chunks, rest + 12, 4);
  memcpy(&h.payload_len, rest + 16, 2);

  if (h.version != PUF_PROTOCOL_VERSION) {
    return;
  }

  if (h.type != MSG_PING &&
      h.type != MSG_INFO &&
      h.type != MSG_READ_ALL &&
      h.type != MSG_RESET &&
      h.type != MSG_SLEEP) {
    return;
  }

  uint8_t payload[32];

  if (h.payload_len > sizeof(payload)) {
    return;
  }

  if (h.payload_len != 0) {

    if (!read_exact(
            payload,
            h.payload_len,
            2000)) {
      return;
    }
  }

  uint32_t rx_crc = 0;

  if (!read_exact(
          reinterpret_cast<uint8_t *>(&rx_crc),
          sizeof(rx_crc),
          2000)) {
    return;
  }

  uint8_t bytes[
      sizeof(HostCommandHeader) + sizeof(payload)];

  memcpy(
      bytes,
      &h,
      sizeof(h));

  if (h.payload_len != 0) {

    memcpy(
        bytes + sizeof(h),
        payload,
        h.payload_len);
  }

  const uint32_t calc =
      crc32_ieee(
          bytes,
          sizeof(h) + h.payload_len);

  if (calc != rx_crc) {
    return;
  }

  switch (h.type) {

    case MSG_PING:
      send_ready();
      break;

    case MSG_INFO:
      send_info();
      break;

    case MSG_READ_ALL:
      send_all(h.measurement_id);
      break;

    case MSG_RESET:
      Serial.flush();
      delay(50);
      ESP.restart();
      break;

    case MSG_SLEEP: {
      uint32_t sleep_ms = 3000;
      if (h.payload_len >= 4) {
        memcpy(&sleep_ms, payload, 4);
      }
      hardware_deep_sleep(sleep_ms);
      break;
    }

    default:
      break;
  }
}

void setup() {

  rtc_boot_counter++;
  if (esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER) {
    rtc_sleep_counter++;
  }

  Serial.begin(115200);

  delay(20);

  send_ready();
}

void loop() {

  if (Serial.available() > 0) {

    process_command();
  }

  delay(1);
}
