/*
 * ESP32 SRAM PUF - Linker Region Probe
 *
 * Target:
 *   ESP32 (classic ESP32 / Xtensa)
 *   Arduino-ESP32 core 3.3.11
 *
 * Purpose:
 *   1. Verify linker-created PUF region.
 *   2. Print linker start/end addresses.
 *   3. Print region size.
 *   4. Read the contents of the region.
 *   5. Check whether normal heap allocations appear
 *      to overlap the PUF region.
 *
 * IMPORTANT:
 *   This is an EXPERIMENTAL validation sketch.
 *   It does not write to the PUF region.
 */

#include <Arduino.h>
#include "esp_heap_caps.h"
#include "esp_system.h"

// These symbols are created by puf_sram.ld
extern "C" {
    extern uint8_t _puf_sram_start[];
    extern uint8_t _puf_sram_end[];
}


// ------------------------------------------------------------
// Configuration
// ------------------------------------------------------------

static constexpr size_t PREVIEW_BYTES = 256;
static constexpr size_t ALLOCATION_SIZE = 1024;


// ------------------------------------------------------------
// Helper functions
// ------------------------------------------------------------

static uintptr_t pufStartAddress()
{
    return reinterpret_cast<uintptr_t>(_puf_sram_start);
}


static uintptr_t pufEndAddress()
{
    return reinterpret_cast<uintptr_t>(_puf_sram_end);
}


static size_t pufSize()
{
    return pufEndAddress() - pufStartAddress();
}


static bool addressInsidePuf(uintptr_t address)
{
    return address >= pufStartAddress() &&
           address <  pufEndAddress();
}


static bool rangeOverlapsPuf(uintptr_t start, size_t length)
{
    if (length == 0)
        return false;

    uintptr_t end = start + length;

    return (start < pufEndAddress()) &&
           (end > pufStartAddress());
}


// ------------------------------------------------------------
// Print linker region information
// ------------------------------------------------------------

void printPufRegion()
{
    uintptr_t start = pufStartAddress();
    uintptr_t end   = pufEndAddress();

    Serial.println();
    Serial.println("========================================");
    Serial.println("PUF LINKER REGION");
    Serial.println("========================================");

    Serial.printf("Start address : 0x%08lX\n",
                  (unsigned long)start);

    Serial.printf("End address   : 0x%08lX\n",
                  (unsigned long)end);

    Serial.printf("Size          : %lu bytes\n",
                  (unsigned long)pufSize());

    Serial.printf("Size          : %lu KB\n",
                  (unsigned long)(pufSize() / 1024));

    Serial.println();
}


// ------------------------------------------------------------
// Read and print first bytes from PUF region
// ------------------------------------------------------------

void dumpPufBytes(size_t count)
{
    if (count > pufSize())
        count = pufSize();

    volatile const uint8_t *puf =
        reinterpret_cast<volatile const uint8_t *>(pufStartAddress());

    Serial.println();
    Serial.println("========================================");
    Serial.println("PUF SRAM CONTENT PREVIEW");
    Serial.println("========================================");

    Serial.printf("Reading %lu bytes...\n",
                  (unsigned long)count);

    for (size_t i = 0; i < count; i++)
    {
        if (i % 16 == 0)
        {
            Serial.printf("\n%04lX : ",
                          (unsigned long)i);
        }

        Serial.printf("%02X ", puf[i]);
    }

    Serial.println();
    Serial.println();
}


// ------------------------------------------------------------
// Calculate simple statistics
// ------------------------------------------------------------

void analyzePufBytes(size_t count)
{
    if (count > pufSize())
        count = pufSize();

    volatile const uint8_t *puf =
        reinterpret_cast<volatile const uint8_t *>(pufStartAddress());

    size_t zeroBits = 0;
    size_t oneBits  = 0;

    uint8_t minValue = 0xFF;
    uint8_t maxValue = 0x00;

    for (size_t i = 0; i < count; i++)
    {
        uint8_t value = puf[i];

        if (value < minValue)
            minValue = value;

        if (value > maxValue)
            maxValue = value;

        for (int bit = 0; bit < 8; bit++)
        {
            if (value & (1 << bit))
                oneBits++;
            else
                zeroBits++;
        }
    }

    size_t totalBits = zeroBits + oneBits;

    Serial.println("========================================");
    Serial.println("PUF BASIC STATISTICS");
    Serial.println("========================================");

    Serial.printf("Bytes analyzed : %lu\n",
                  (unsigned long)count);

    Serial.printf("Bits analyzed  : %lu\n",
                  (unsigned long)totalBits);

    Serial.printf("Zero bits      : %lu\n",
                  (unsigned long)zeroBits);

    Serial.printf("One bits       : %lu\n",
                  (unsigned long)oneBits);

    if (totalBits > 0)
    {
        float onePercentage =
            (100.0f * oneBits) / totalBits;

        Serial.printf("One percentage : %.2f %%\n",
                      onePercentage);
    }

    Serial.printf("Minimum byte   : 0x%02X\n", minValue);
    Serial.printf("Maximum byte   : 0x%02X\n", maxValue);

    Serial.println();
}


// ------------------------------------------------------------
// Heap allocation overlap test
// ------------------------------------------------------------

void testHeapAllocation()
{
    Serial.println("========================================");
    Serial.println("HEAP OVERLAP TEST");
    Serial.println("========================================");

    Serial.printf("Free heap before allocation : %lu bytes\n",
                  (unsigned long)ESP.getFreeHeap());

    void *ptr = malloc(ALLOCATION_SIZE);

    if (ptr == nullptr)
    {
        Serial.println("ERROR: malloc() failed.");
        return;
    }

    uintptr_t address =
        reinterpret_cast<uintptr_t>(ptr);

    Serial.printf("malloc address             : 0x%08lX\n",
                  (unsigned long)address);

    Serial.printf("malloc size                : %lu bytes\n",
                  (unsigned long)ALLOCATION_SIZE);

    if (rangeOverlapsPuf(address, ALLOCATION_SIZE))
    {
        Serial.println();
        Serial.println("*** WARNING ***");
        Serial.println("Heap allocation OVERLAPS PUF REGION.");
        Serial.println("The linker carve-out is NOT safe yet.");
    }
    else
    {
        Serial.println("Result: No overlap detected.");
    }

    free(ptr);

    Serial.printf("Free heap after free       : %lu bytes\n",
                  (unsigned long)ESP.getFreeHeap());

    Serial.println();
}


// ------------------------------------------------------------
// Print ESP32 memory information
// ------------------------------------------------------------

void printMemoryInfo()
{
    Serial.println("========================================");
    Serial.println("ESP32 MEMORY INFORMATION");
    Serial.println("========================================");

    Serial.printf("Free heap          : %lu bytes\n",
                  (unsigned long)ESP.getFreeHeap());

    Serial.printf("Minimum free heap  : %lu bytes\n",
                  (unsigned long)ESP.getMinFreeHeap());

    Serial.printf("Largest free block : %lu bytes\n",
                  (unsigned long)ESP.getMaxAllocHeap());

    Serial.println();
}


// ------------------------------------------------------------
// Main setup
// ------------------------------------------------------------

void setup()
{
    Serial.begin(115200);

    delay(2000);

    Serial.println();
    Serial.println();
    Serial.println("########################################");
    Serial.println("# ESP32 SRAM PUF LINKER PROBE");
    Serial.println("########################################");

    Serial.println();
    Serial.printf("Chip model: %s\n",
                  ESP.getChipModel());

    Serial.printf("Chip revision: %d\n",
                  ESP.getChipRevision());

    Serial.printf("CPU frequency: %lu MHz\n",
                  (unsigned long)(ESP.getCpuFreqMHz()));

    Serial.println();

    // 1. Print linker region
    printPufRegion();

    // 2. Validate expected size
    if (pufSize() == 16 * 1024)
    {
        Serial.println("SIZE CHECK: PASS");
        Serial.println("Detected 16 KB PUF region.");
    }
    else
    {
        Serial.println("SIZE CHECK: WARNING");
        Serial.printf("Expected 16384 bytes, detected %lu bytes.\n",
                      (unsigned long)pufSize());
    }

    Serial.println();

    // 3. Memory information
    printMemoryInfo();

    // 4. Read the SRAM region
    dumpPufBytes(PREVIEW_BYTES);

    // 5. Basic statistical analysis
    analyzePufBytes(PREVIEW_BYTES);

    // 6. Check normal heap allocation
    testHeapAllocation();

    Serial.println("========================================");
    Serial.println("INITIAL PROBE COMPLETE");
    Serial.println("========================================");

    Serial.println();
    Serial.println("IMPORTANT:");
    Serial.println("This sketch only READS the linker region.");
    Serial.println("It does NOT write to the region.");
    Serial.println();
}


// ------------------------------------------------------------
// Loop
// ------------------------------------------------------------

void loop()
{
    /*
     * Nothing is performed continuously.
     *
     * For the first experiment we want to observe
     * the SRAM contents after each fresh boot.
     */

    delay(1000);
}