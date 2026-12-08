#include <Arduino.h>

#include "esp_heap_caps.h"
#include "esp_system.h"
#include "esp_chip_info.h"
#include "soc/soc.h"
#include "soc/soc_memory_layout.h"

// ============================================================
// Configuration
// ============================================================

static const uint32_t SOC_DRAM_LOW_ADDR  = 0x3FFAE000;
static const uint32_t SOC_DRAM_HIGH_ADDR = 0x40000000;

// Candidate region identified during linker/map investigation.
// IMPORTANT: This is ONLY reported/inspected.
// We are NOT treating it as a validated PUF region yet.
static const uint32_t CANDIDATE_START = 0x3FFAF000;
static const uint32_t CANDIDATE_END   = 0x3FFAF800;

// ============================================================
// Helpers
// ============================================================

void printSeparator()
{
    Serial.println();
    Serial.println("============================================================");
}

void printChipInfo()
{
    printSeparator();
    Serial.println("CHIP INFORMATION");
    printSeparator();

    esp_chip_info_t chip_info;
    esp_chip_info(&chip_info);

    Serial.printf("Chip revision       : %d\n", chip_info.revision);
    Serial.printf("CPU cores           : %d\n", chip_info.cores);

    Serial.printf("Chip features       : 0x%08X\n",
                  (unsigned int)chip_info.features);

    Serial.printf("ESP.getChipRevision : %d\n",
                  ESP.getChipRevision());

    Serial.printf("CPU frequency       : %u MHz\n",
                  (unsigned int)ESP.getCpuFreqMHz());

    Serial.printf("Flash size          : %u bytes\n",
                  (unsigned int)ESP.getFlashChipSize());

    Serial.printf("Free heap            : %u bytes\n",
                  (unsigned int)ESP.getFreeHeap());

    Serial.printf("Heap size            : %u bytes\n",
                  (unsigned int)ESP.getHeapSize());

    Serial.printf("Min free heap        : %u bytes\n",
                  (unsigned int)ESP.getMinFreeHeap());
}

void printMemoryConstants()
{
    printSeparator();
    Serial.println("MEMORY CONSTANTS");
    printSeparator();

    Serial.printf("SOC_DRAM_LOW         : 0x%08X\n",
                  (unsigned int)SOC_DRAM_LOW_ADDR);

    Serial.printf("SOC_DRAM_HIGH        : 0x%08X\n",
                  (unsigned int)SOC_DRAM_HIGH_ADDR);

    Serial.printf("Candidate START      : 0x%08X\n",
                  (unsigned int)CANDIDATE_START);

    Serial.printf("Candidate END        : 0x%08X\n",
                  (unsigned int)CANDIDATE_END);

    Serial.printf("Candidate SIZE       : %u bytes\n",
                  (unsigned int)(CANDIDATE_END - CANDIDATE_START));
}

void printCapabilityInfo()
{
    printSeparator();
    Serial.println("HEAP CAPABILITY INFORMATION");
    printSeparator();

    Serial.printf(
        "MALLOC_CAP_INTERNAL free       : %u bytes\n",
        (unsigned int)heap_caps_get_free_size(MALLOC_CAP_INTERNAL)
    );

    Serial.printf(
        "MALLOC_CAP_INTERNAL largest    : %u bytes\n",
        (unsigned int)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL)
    );

    Serial.printf(
        "MALLOC_CAP_8BIT free           : %u bytes\n",
        (unsigned int)heap_caps_get_free_size(MALLOC_CAP_8BIT)
    );

    Serial.printf(
        "MALLOC_CAP_8BIT largest        : %u bytes\n",
        (unsigned int)heap_caps_get_largest_free_block(MALLOC_CAP_8BIT)
    );

    Serial.printf(
        "MALLOC_CAP_32BIT free          : %u bytes\n",
        (unsigned int)heap_caps_get_free_size(MALLOC_CAP_32BIT)
    );

    Serial.printf(
        "MALLOC_CAP_32BIT largest       : %u bytes\n",
        (unsigned int)heap_caps_get_largest_free_block(MALLOC_CAP_32BIT)
    );
}

// ============================================================
// CRITICAL: Print actual registered heap regions
// ============================================================

void printHeapRegionAddresses()
{
    printSeparator();
    Serial.println("PER-REGION HEAP INFORMATION");
    Serial.println("GROUND-TRUTH ESP-IDF HEAP REGISTRATION");
    printSeparator();

    Serial.println();
    Serial.println("---- MALLOC_CAP_INTERNAL ----");

    heap_caps_print_heap_info(MALLOC_CAP_INTERNAL);

    Serial.println();
    Serial.println("---- MALLOC_CAP_8BIT ----");

    heap_caps_print_heap_info(MALLOC_CAP_8BIT);

    Serial.println();
    Serial.println("---- MALLOC_CAP_32BIT ----");

    heap_caps_print_heap_info(MALLOC_CAP_32BIT);
}

// ============================================================
// Candidate address inspection
//
// DO NOT write to this region.
// We only perform volatile READS for reconnaissance.
// ============================================================

void inspectCandidateRegion()
{
    printSeparator();
    Serial.println("CANDIDATE REGION RECONNAISSANCE");
    printSeparator();

    Serial.printf("START : 0x%08X\n",
                  (unsigned int)CANDIDATE_START);

    Serial.printf("END   : 0x%08X\n",
                  (unsigned int)CANDIDATE_END);

    Serial.printf("SIZE  : %u bytes\n",
                  (unsigned int)(CANDIDATE_END - CANDIDATE_START));

    Serial.println();
    Serial.println("WARNING:");
    Serial.println("This test performs READS ONLY.");
    Serial.println("No write operation will be performed.");
    Serial.println();

    volatile const uint8_t *ptr =
        reinterpret_cast<volatile const uint8_t *>(CANDIDATE_START);

    uint32_t zero_count = 0;
    uint32_t ff_count = 0;
    uint32_t other_count = 0;

    const uint32_t size =
        CANDIDATE_END - CANDIDATE_START;

    for (uint32_t i = 0; i < size; i++)
    {
        uint8_t value = ptr[i];

        if (value == 0x00)
            zero_count++;
        else if (value == 0xFF)
            ff_count++;
        else
            other_count++;
    }

    Serial.printf("0x00 bytes : %u\n",
                  (unsigned int)zero_count);

    Serial.printf("0xFF bytes : %u\n",
                  (unsigned int)ff_count);

    Serial.printf("Other      : %u\n",
                  (unsigned int)other_count);

    Serial.println();
    Serial.println("First 64 bytes:");

    for (uint32_t i = 0; i < 64 && i < size; i++)
    {
        if (i % 16 == 0)
            Serial.printf("\n0x%08X : ",
                          (unsigned int)(CANDIDATE_START + i));

        Serial.printf("%02X ", ptr[i]);
    }

    Serial.println();
}

// ============================================================
// Address validity check
// ============================================================

void checkCandidateAddress()
{
    printSeparator();
    Serial.println("CANDIDATE RANGE CHECK");
    printSeparator();

    bool valid_order =
        (CANDIDATE_START < CANDIDATE_END);

    bool inside_dram =
        (CANDIDATE_START >= SOC_DRAM_LOW_ADDR) &&
        (CANDIDATE_END <= SOC_DRAM_HIGH_ADDR);

    Serial.printf("Valid range order    : %s\n",
                  valid_order ? "YES" : "NO");

    Serial.printf("Inside DRAM window   : %s\n",
                  inside_dram ? "YES" : "NO");

    if (inside_dram)
    {
        Serial.println();
        Serial.println(
            "The candidate lies inside the ESP32 DRAM address window."
        );
    }
    else
    {
        Serial.println();
        Serial.println(
            "WARNING: Candidate is outside the configured DRAM window."
        );
    }
}

// ============================================================
// Setup
// ============================================================

void setup()
{
    Serial.begin(115200);

    delay(2000);

    Serial.println();
    Serial.println();
    printSeparator();
    Serial.println("ESP32 SRAM / HEAP RECONNAISSANCE");
    Serial.println("ESP32-D0WDQ6 / Arduino-ESP32 3.3.11");
    printSeparator();

    printChipInfo();

    printMemoryConstants();

    checkCandidateAddress();

    printCapabilityInfo();

    // Most important output for current investigation.
    printHeapRegionAddresses();

    // READ ONLY.
    // This does NOT modify the candidate region.
    inspectCandidateRegion();

    printSeparator();
    Serial.println("RECONNAISSANCE COMPLETE");
    printSeparator();
}

void loop()
{
    // Nothing here.
}