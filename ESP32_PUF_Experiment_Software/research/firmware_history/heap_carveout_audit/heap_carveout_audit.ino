#include <Arduino.h>
#include <stdint.h>
#include <stdlib.h>
#include <esp_heap_caps.h>
#include "heap_memory_layout.h"

/*
 * ============================================================
 * ESP32 SRAM-PUF COMBINATION AUDIT
 *
 * A = 64 KiB
 * B = 64 KiB
 * C = 16 KiB
 *
 * TOTAL = 144 KiB
 *
 * This sketch performs:
 *   1. Heap accessibility checks
 *   2. Available-memory reservation checks
 *   3. malloc overlap checks
 *
 * No writes are intentionally performed to PUF memory.
 * ============================================================
 */

struct Region {
  const char *name;
  uintptr_t start;
  uintptr_t end;
};

/* ------------------------------------------------------------
 * Combination under test
 * ------------------------------------------------------------ */

constexpr uintptr_t PUF_A_START = 0x3FFC71F8UL;
constexpr uintptr_t PUF_A_END   = 0x3FFD71F8UL;   // 64 KiB

constexpr uintptr_t PUF_B_START = 0x4008F674UL;
constexpr uintptr_t PUF_B_END   = 0x4009F674UL;   // 64 KiB

constexpr uintptr_t PUF_C_START = 0x3FFB9A20UL;
constexpr uintptr_t PUF_C_END   = 0x3FFBDA20UL;   // 16 KiB

const Region pufs[] = {
    {"PUF-A", PUF_A_START, PUF_A_END},
    {"PUF-B", PUF_B_START, PUF_B_END},
    {"PUF-C", PUF_C_START, PUF_C_END}
};

constexpr size_t PUF_COUNT = sizeof(pufs) / sizeof(pufs[0]);

/* ------------------------------------------------------------
 * Helpers
 * ------------------------------------------------------------ */

static size_t region_size(const Region &r)
{
  return r.end - r.start;
}

static bool address_in_region(uintptr_t addr, const Region &r)
{
  return addr >= r.start && addr < r.end;
}

static bool ranges_overlap(
    uintptr_t a_start,
    uintptr_t a_end,
    uintptr_t b_start,
    uintptr_t b_end)
{
  return (a_start < b_end) && (b_start < a_end);
}

static void print_region(const Region &r)
{
  size_t bytes = region_size(r);

  Serial.printf(
      "%s: 0x%08lX - 0x%08lX | %lu bytes | %.2f KiB\n",
      r.name,
      (unsigned long)r.start,
      (unsigned long)r.end,
      (unsigned long)bytes,
      bytes / 1024.0
  );
}

/* ------------------------------------------------------------
 * Heap accessibility test
 * ------------------------------------------------------------ */

static bool address_is_heap(uintptr_t addr)
{
  return heap_caps_check_integrity_addr(
      static_cast<intptr_t>(addr),
      false
  );
}

static void audit_heap_region(const Region &r)
{
  Serial.println();
  Serial.printf("=== %s HEAP AUDIT ===\n", r.name);
  print_region(r);

  const uintptr_t points[] = {
      r.start,
      r.start + (r.end - r.start) / 4,
      r.start + (r.end - r.start) / 2,
      r.start + 3 * (r.end - r.start) / 4,
      r.end - 4
  };

  bool any_heap = false;

  for (uintptr_t addr : points) {
    bool heap = address_is_heap(addr);

    Serial.printf(
        "0x%08lX -> %s\n",
        (unsigned long)addr,
        heap ? "HEAP" : "NOT HEAP"
    );

    if (heap) {
      any_heap = true;
    }
  }

  if (any_heap) {
    Serial.printf(
        "%s RESULT: FAIL - HEAP ACCESSIBLE\n",
        r.name
    );
  } else {
    Serial.printf(
        "%s RESULT: PASS - NOT HEAP ACCESSIBLE\n",
        r.name
    );
  }
}

/* ------------------------------------------------------------
 * Available memory audit
 * ------------------------------------------------------------ */

static void audit_available_memory()
{
  Serial.println();
  Serial.println("========================================");
  Serial.println(" AVAILABLE MEMORY AFTER RESERVATIONS");
  Serial.println("========================================");

  size_t max_regions =
      soc_get_available_memory_region_max_count();

  soc_memory_region_t *regions =
      static_cast<soc_memory_region_t *>(
          malloc(max_regions * sizeof(soc_memory_region_t))
      );

  if (!regions) {
    Serial.println("ERROR: Could not allocate region table.");
    return;
  }

  size_t count =
      soc_get_available_memory_regions(regions);

  Serial.printf(
      "Maximum possible region entries: %lu\n",
      (unsigned long)max_regions
  );

  Serial.printf(
      "Available regions returned: %lu\n",
      (unsigned long)count
  );

  for (size_t i = 0; i < count; ++i) {
    uintptr_t start =
        static_cast<uintptr_t>(regions[i].start);

    uintptr_t end =
        start + regions[i].size;

    Serial.printf(
        "[%02lu] 0x%08lX - 0x%08lX | size=%lu | type=%lu | iram=0x%08lX | startup_stack=%s\n",
        (unsigned long)i,
        (unsigned long)start,
        (unsigned long)end,
        (unsigned long)regions[i].size,
        (unsigned long)regions[i].type,
        (unsigned long)regions[i].iram_address,
        regions[i].startup_stack ? "YES" : "NO"
    );
  }

  Serial.println();
  Serial.println("========================================");
  Serial.println(" PUF RESERVATION PRESENCE CHECK");
  Serial.println("========================================");

  for (size_t p = 0; p < PUF_COUNT; ++p) {

    bool overlap_found = false;

    for (size_t i = 0; i < count; ++i) {

      uintptr_t region_start =
          static_cast<uintptr_t>(regions[i].start);

      uintptr_t region_end =
          region_start + regions[i].size;

      if (ranges_overlap(
              pufs[p].start,
              pufs[p].end,
              region_start,
              region_end))
      {
        overlap_found = true;

        Serial.printf(
            "%s overlaps available region "
            "0x%08lX - 0x%08lX\n",
            pufs[p].name,
            (unsigned long)region_start,
            (unsigned long)region_end
        );
      }
    }

    if (overlap_found) {
      Serial.printf(
          "%s : FAIL - appears in available memory\n",
          pufs[p].name
      );
    } else {
      Serial.printf(
          "%s : PASS - absent from available memory\n",
          pufs[p].name
      );
    }
  }

  free(regions);
}

/* ------------------------------------------------------------
 * malloc overlap audit
 * ------------------------------------------------------------ */

static void audit_malloc_overlap()
{
  Serial.println();
  Serial.println("========================================");
  Serial.println(" MALLOC OVERLAP AUDIT");
  Serial.println("========================================");

  bool any_overlap = false;

  for (int i = 0; i < 10; ++i) {

    constexpr size_t ALLOC_SIZE = 1024;

    void *ptr = malloc(ALLOC_SIZE);

    if (!ptr) {
      Serial.printf(
          "malloc[%d] -> allocation failed\n",
          i
      );
      continue;
    }

    uintptr_t start =
        reinterpret_cast<uintptr_t>(ptr);

    uintptr_t end =
        start + ALLOC_SIZE;

    bool overlap = false;

    for (size_t p = 0; p < PUF_COUNT; ++p) {

      if (ranges_overlap(
              start,
              end,
              pufs[p].start,
              pufs[p].end))
      {
        overlap = true;
        any_overlap = true;

        Serial.printf(
            "malloc[%d] -> 0x%08lX - 0x%08lX | OVERLAPS %s\n",
            i,
            (unsigned long)start,
            (unsigned long)end,
            pufs[p].name
        );
      }
    }

    if (!overlap) {
      Serial.printf(
          "malloc[%d] -> 0x%08lX - 0x%08lX | outside all PUF regions\n",
          i,
          (unsigned long)start,
          (unsigned long)end
      );
    }

    free(ptr);
  }

  if (any_overlap) {
    Serial.println(
        "MALLOC RESULT: FAIL - PUF OVERLAP DETECTED"
    );
  } else {
    Serial.println(
        "MALLOC RESULT: PASS - NO PUF OVERLAP"
    );
  }
}

/* ------------------------------------------------------------
 * Configuration summary
 * ------------------------------------------------------------ */

static void print_configuration()
{
  size_t total = 0;

  for (size_t i = 0; i < PUF_COUNT; ++i) {
    total += region_size(pufs[i]);
  }

  Serial.println("========================================");
  Serial.println(" ESP32 SRAM-PUF COMBINATION AUDIT");
  Serial.println("========================================");

  Serial.println("No writes are intentionally performed to PUF memory.");
  Serial.println();

  for (size_t i = 0; i < PUF_COUNT; ++i) {
    print_region(pufs[i]);
  }

  Serial.println();

  Serial.printf(
      "TOTAL RESERVED: %lu bytes (%.2f KiB)\n",
      (unsigned long)total,
      total / 1024.0
  );

  Serial.println();
}

/* ------------------------------------------------------------
 * Arduino setup / loop
 * ------------------------------------------------------------ */

void setup()
{
  Serial.begin(115200);
  delay(1500);

  print_configuration();

  Serial.println("========================================");
  Serial.println(" HEAP ACCESSIBILITY TESTS");
  Serial.println("========================================");

  for (size_t i = 0; i < PUF_COUNT; ++i) {
    audit_heap_region(pufs[i]);
  }

  audit_available_memory();

  audit_malloc_overlap();

  Serial.println();
  Serial.println("========================================");
  Serial.println(" AUDIT COMPLETE");
  Serial.println("========================================");
}

void loop()
{
  delay(1000);
}