#include <Arduino.h>
#include <stdint.h>
#include <stdlib.h>
#include <esp_heap_caps.h>
#include "heap_memory_layout.h"
struct Region {
  const char *name;
  uintptr_t start;
  uintptr_t end;
};
struct Span {
  const char *name;
  uintptr_t start;
  uintptr_t end;
};
constexpr uintptr_t PUF_A_START = 0x3FFC71F8UL;
constexpr uintptr_t PUF_A_END   = 0x3FFDB1F8UL;
constexpr uintptr_t PUF_C_START = 0x3FFB9A20UL;
constexpr uintptr_t PUF_C_END   = 0x3FFBDA20UL;
const Region pufs[] = {
    {"PUF-A", PUF_A_START, PUF_A_END},
    {"PUF-C", PUF_C_START, PUF_C_END}
};
constexpr size_t PUF_COUNT = sizeof(pufs) / sizeof(pufs[0]);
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
  const size_t bytes = r.end - r.start;
  Serial.printf(
      "%s: 0x%08lX - 0x%08lX | %lu bytes | %.2f KiB\n",
      r.name,
      (unsigned long)r.start,
      (unsigned long)r.end,
      (unsigned long)bytes,
      bytes / 1024.0
  );
}
static void audit_available_memory()
{
  Serial.println();
  Serial.println("========================================");
  Serial.println(" AVAILABLE MEMORY AFTER RESERVATIONS");
  Serial.println("========================================");
  const size_t max_regions =
      soc_get_available_memory_region_max_count();
  soc_memory_region_t *regions =
      static_cast<soc_memory_region_t *>(
          malloc(max_regions * sizeof(soc_memory_region_t))
      );
  if (!regions) {
    Serial.println("FAIL: Could not allocate region table.");
    return;
  }
  const size_t count =
      soc_get_available_memory_regions(regions);
  Serial.printf(
      "Available regions returned: %lu\n",
      (unsigned long)count
  );
  for (size_t i = 0; i < count; ++i) {
    const uintptr_t start =
        static_cast<uintptr_t>(regions[i].start);
    const uintptr_t end =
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
  Serial.println("PUF RESERVATION PRESENCE CHECK");
  bool all_absent = true;
  for (size_t p = 0; p < PUF_COUNT; ++p) {
    bool overlap_found = false;
    for (size_t i = 0; i < count; ++i) {
      const uintptr_t start =
          static_cast<uintptr_t>(regions[i].start);
      const uintptr_t end =
          start + regions[i].size;
      if (ranges_overlap(
              pufs[p].start,
              pufs[p].end,
              start,
              end))
      {
        overlap_found = true;
        Serial.printf(
            "FAIL: %s overlaps available region "
            "0x%08lX - 0x%08lX\n",
            pufs[p].name,
            (unsigned long)start,
            (unsigned long)end
        );
      }
    }
    if (!overlap_found) {
      Serial.printf(
          "PASS: %s absent from available memory\n",
          pufs[p].name
      );
    } else {
      all_absent = false;
    }
  }
  Serial.printf(
      "\nReservation check: %s\n",
      all_absent ? "PASS" : "FAIL"
  );
  free(regions);
}
static void audit_heap_integrity_points()
{
  Serial.println();
  Serial.println("========================================");
  Serial.println(" HEAP INTEGRITY POINT CHECK");
  Serial.println("========================================");
  bool unexpected = false;
  for (size_t p = 0; p < PUF_COUNT; ++p) {
    const Region &r = pufs[p];
    const uintptr_t points[] = {
        r.start,
        r.start + (r.end - r.start) / 4,
        r.start + (r.end - r.start) / 2,
        r.start + 3 * (r.end - r.start) / 4,
        r.end - 4
    };
    Serial.printf("\n%s\n", r.name);
    bool any_integrity_true = false;
    for (uintptr_t addr : points) {
      const bool ok =
          heap_caps_check_integrity_addr(
              static_cast<intptr_t>(addr),
              false);
      Serial.printf(
          "0x%08lX -> %s\n",
          (unsigned long)addr,
          ok ? "HEAP/VALID" : "NOT HEAP"
      );
      if (ok) {
        any_integrity_true = true;
      }
    }
    if (any_integrity_true) {
      Serial.printf(
          "%s RESULT: FAIL - address reported as heap/valid\n",
          r.name
      );
      unexpected = true;
    } else {
      Serial.printf(
          "%s RESULT: PASS - no tested point reported as heap\n",
          r.name
      );
    }
  }
  if (unexpected) {
    Serial.println("Heap integrity point check: FAIL");
  } else {
    Serial.println("Heap integrity point check: PASS");
  }
}
static void audit_malloc_stress()
{
  Serial.println();
  Serial.println("========================================");
  Serial.println(" MALLOC STRESS / PUF OVERLAP AUDIT");
  Serial.println("========================================");
  constexpr size_t BLOCK_SIZE = 1024;
  constexpr size_t BLOCK_COUNT = 64;
  void *blocks[BLOCK_COUNT] = {};
  bool any_overlap = false;
  size_t successful = 0;
  for (size_t i = 0; i < BLOCK_COUNT; ++i) {
    blocks[i] = malloc(BLOCK_SIZE);
    if (!blocks[i]) {
      Serial.printf(
          "malloc[%02lu] -> FAILED\n",
          (unsigned long)i
      );
      continue;
    }
    ++successful;
    const uintptr_t start =
        reinterpret_cast<uintptr_t>(blocks[i]);
    const uintptr_t end =
        start + BLOCK_SIZE;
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
            "FAIL: malloc[%02lu] 0x%08lX - 0x%08lX overlaps %s\n",
            (unsigned long)i,
            (unsigned long)start,
            (unsigned long)end,
            pufs[p].name
        );
      }
    }
    if (!overlap) {
      Serial.printf(
          "PASS: malloc[%02lu] 0x%08lX - 0x%08lX outside PUF\n",
          (unsigned long)i,
          (unsigned long)start,
          (unsigned long)end
      );
    }
    memset(blocks[i], 0xA5, BLOCK_SIZE);
  }
  Serial.printf(
      "\nSuccessful allocations: %lu/%lu\n",
      (unsigned long)successful,
      (unsigned long)BLOCK_COUNT
  );
  for (size_t i = 0; i < BLOCK_COUNT; ++i) {
    if (blocks[i]) {
      free(blocks[i]);
    }
  }
  if (any_overlap) {
    Serial.println("MALLOC RESULT: FAIL - PUF OVERLAP DETECTED");
  } else {
    Serial.println("MALLOC RESULT: PASS - NO PUF OVERLAP");
  }
}
void setup()
{
  Serial.begin(115200);
  delay(1500);
  Serial.println();
  Serial.println("========================================");
  Serial.println(" ESP32 SRAM-PUF v2.3 RUNTIME AUDIT");
  Serial.println("========================================");
  Serial.printf(
      "Reset reason: %d\n",
      (int)esp_reset_reason()
  );
  Serial.println();
  Serial.println("PUF MEMORY MAP");
  for (size_t i = 0; i < PUF_COUNT; ++i) {
    print_region(pufs[i]);
  }
  Serial.println();
  Serial.println(
      "No intentional reads or writes are performed "
      "against the PUF regions."
  );
  audit_available_memory();
  audit_heap_integrity_points();
  audit_malloc_stress();
  Serial.println();
  Serial.println("========================================");
  Serial.println(" RUNTIME AUDIT COMPLETE");
  Serial.println("========================================");
}
void loop()
{
  delay(1000);
}


