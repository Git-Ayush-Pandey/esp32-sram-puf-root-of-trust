#include <Arduino.h>

#include "esp_system.h"
#include "esp_heap_caps.h"
#include "esp_memory_utils.h"
#include "soc/soc_memory_layout.h"

// ============================================================
// ESP32 SRAM MEMORY RECONNAISSANCE
//
// PURPOSE:
//   Determine:
//     1. Total heap
//     2. Free heap
//     3. Largest contiguous blocks
//     4. Physical heap region addresses
//     5. Size of each heap region
//
// IMPORTANT:
//   NO SRAM IS RESERVED.
//   NO MEMORY IS MODIFIED.
//   NO PUF REGION IS CREATED.
//
// This is an observation-only firmware.
// ============================================================


// ============================================================
// PRINT BASIC HEAP INFORMATION
// ============================================================

void printBasicHeapInfo()
{
    Serial.println();
    Serial.println("============================================================");
    Serial.println("BASIC HEAP INFORMATION");
    Serial.println("============================================================");

    Serial.printf(
        "Total heap          : %u bytes (%.2f KB)\n",
        ESP.getHeapSize(),
        ESP.getHeapSize() / 1024.0
    );

    Serial.printf(
        "Free heap           : %u bytes (%.2f KB)\n",
        ESP.getFreeHeap(),
        ESP.getFreeHeap() / 1024.0
    );

    Serial.printf(
        "Largest free block  : %u bytes (%.2f KB)\n",
        ESP.getMaxAllocHeap(),
        ESP.getMaxAllocHeap() / 1024.0
    );

    Serial.printf(
        "Min free heap       : %u bytes (%.2f KB)\n",
        ESP.getMinFreeHeap(),
        ESP.getMinFreeHeap() / 1024.0
    );

    Serial.printf(
        "8-bit free          : %u bytes (%.2f KB)\n",
        heap_caps_get_free_size(MALLOC_CAP_8BIT),
        heap_caps_get_free_size(MALLOC_CAP_8BIT) / 1024.0
    );

    Serial.printf(
        "8-bit largest block : %u bytes (%.2f KB)\n",
        heap_caps_get_largest_free_block(MALLOC_CAP_8BIT),
        heap_caps_get_largest_free_block(MALLOC_CAP_8BIT) / 1024.0
    );

    Serial.printf(
        "DMA free            : %u bytes (%.2f KB)\n",
        heap_caps_get_free_size(MALLOC_CAP_DMA),
        heap_caps_get_free_size(MALLOC_CAP_DMA) / 1024.0
    );
}


// ============================================================
// PRINT SOC MEMORY REGIONS
// ============================================================

void printSOCMemoryRegions()
{
    Serial.println();
    Serial.println("============================================================");
    Serial.println("SOC MEMORY REGIONS");
    Serial.println("============================================================");

    Serial.println(
        "The following are the ESP32's hardware-defined memory"
    );

    Serial.println(
        "regions exposed by the ESP32 Arduino/IDF headers."
    );

    Serial.println();

    Serial.printf(
        "SOC_DRAM_LOW  : 0x%08X\n",
        (unsigned)SOC_DRAM_LOW
    );

    Serial.printf(
        "SOC_DRAM_HIGH : 0x%08X\n",
        (unsigned)SOC_DRAM_HIGH
    );

    Serial.printf(
        "SOC_IRAM_LOW  : 0x%08X\n",
        (unsigned)SOC_IRAM_LOW
    );

    Serial.printf(
        "SOC_IRAM_HIGH : 0x%08X\n",
        (unsigned)SOC_IRAM_HIGH
    );

#ifdef SOC_RTC_DRAM_LOW
    Serial.printf(
        "RTC DRAM LOW  : 0x%08X\n",
        (unsigned)SOC_RTC_DRAM_LOW
    );
#endif

#ifdef SOC_RTC_DRAM_HIGH
    Serial.printf(
        "RTC DRAM HIGH : 0x%08X\n",
        (unsigned)SOC_RTC_DRAM_HIGH
    );
#endif
}


// ============================================================
// CAPABILITY ANALYSIS
// ============================================================

void printCapabilityInfo(
    const char* name,
    uint32_t capability
)
{
    size_t freeSize =
        heap_caps_get_free_size(capability);

    size_t largest =
        heap_caps_get_largest_free_block(capability);

    Serial.println();
    Serial.printf(
        "[%s]\n",
        name
    );

    Serial.printf(
        "Free           : %u bytes (%.2f KB)\n",
        (unsigned)freeSize,
        freeSize / 1024.0
    );

    Serial.printf(
        "Largest block  : %u bytes (%.2f KB)\n",
        (unsigned)largest,
        largest / 1024.0
    );
}


// ============================================================
// CAPABILITY REPORT
// ============================================================

void printCapabilities()
{
    Serial.println();
    Serial.println("============================================================");
    Serial.println("MEMORY CAPABILITY ANALYSIS");
    Serial.println("============================================================");

    printCapabilityInfo(
        "8-BIT",
        MALLOC_CAP_8BIT
    );

    printCapabilityInfo(
        "32-BIT",
        MALLOC_CAP_32BIT
    );

    printCapabilityInfo(
        "INTERNAL",
        MALLOC_CAP_INTERNAL
    );

    printCapabilityInfo(
        "DMA",
        MALLOC_CAP_DMA
    );
}


// ============================================================
// CONTIGUOUS ALLOCATION TEST
//
// This is NOT a reservation.
// Memory is allocated temporarily and immediately freed.
//
// It tells us how large a contiguous block the current heap
// can actually provide.
// ============================================================

void testAllocation(
    size_t size
)
{
    void* ptr =
        heap_caps_malloc(
            size,
            MALLOC_CAP_8BIT | MALLOC_CAP_INTERNAL
        );

    if (ptr != nullptr)
    {
        Serial.printf(
            "%7u bytes (%7.2f KB) : YES 0x%08X\n",
            (unsigned)size,
            size / 1024.0,
            (unsigned)(uintptr_t)ptr
        );

        heap_caps_free(ptr);
    }
    else
    {
        Serial.printf(
            "%7u bytes (%7.2f KB) : NO\n",
            (unsigned)size,
            size / 1024.0
        );
    }
}


// ============================================================
// CONTIGUOUS TEST
// ============================================================

void printContiguousTests()
{
    Serial.println();
    Serial.println("============================================================");
    Serial.println("CONTIGUOUS INTERNAL SRAM TEST");
    Serial.println("============================================================");

    Serial.println(
        "Temporary allocations only. Nothing remains allocated."
    );

    Serial.println();

    testAllocation(16 * 1024);
    testAllocation(32 * 1024);
    testAllocation(48 * 1024);
    testAllocation(64 * 1024);
    testAllocation(80 * 1024);
    testAllocation(96 * 1024);
    testAllocation(100 * 1024);
    testAllocation(104 * 1024);
    testAllocation(108 * 1024);
    testAllocation(112 * 1024);
    testAllocation(128 * 1024);
    testAllocation(160 * 1024);
    testAllocation(192 * 1024);
    testAllocation(200 * 1024);
}


// ============================================================
// 200 KB ANALYSIS
// ============================================================

void print200KBAnalysis()
{
    const size_t target =
        200 * 1024;

    size_t freeInternal =
        heap_caps_get_free_size(
            MALLOC_CAP_INTERNAL
        );

    size_t free8bit =
        heap_caps_get_free_size(
            MALLOC_CAP_8BIT
        );

    size_t largest =
        heap_caps_get_largest_free_block(
            MALLOC_CAP_INTERNAL
        );

    Serial.println();
    Serial.println("============================================================");
    Serial.println("200 KB PUF ANALYSIS");
    Serial.println("============================================================");

    Serial.printf(
        "Target             : %u bytes (%.2f KB)\n",
        (unsigned)target,
        target / 1024.0
    );

    Serial.printf(
        "Internal free      : %u bytes (%.2f KB)\n",
        (unsigned)freeInternal,
        freeInternal / 1024.0
    );

    Serial.printf(
        "8-bit free         : %u bytes (%.2f KB)\n",
        (unsigned)free8bit,
        free8bit / 1024.0
    );

    Serial.printf(
        "Largest block      : %u bytes (%.2f KB)\n",
        (unsigned)largest,
        largest / 1024.0
    );

    if (freeInternal >= target)
    {
        Serial.println(
            "TOTAL FREE MEMORY >= 200 KB"
        );
    }
    else
    {
        Serial.println(
            "TOTAL FREE MEMORY < 200 KB"
        );
    }

    if (largest >= target)
    {
        Serial.println(
            "A SINGLE 200 KB BLOCK IS POSSIBLE"
        );
    }
    else
    {
        Serial.println(
            "A SINGLE 200 KB BLOCK IS NOT POSSIBLE"
        );
    }

    Serial.println();
    Serial.println(
        "IMPORTANT:"
    );

    Serial.println(
        "Total free memory and contiguous free memory are different."
    );

    Serial.println(
        "For our PUF design we may use multiple physical regions."
    );
}


// ============================================================
// RESET INFORMATION
// ============================================================

const char* resetReasonName(
    esp_reset_reason_t reason
)
{
    switch (reason)
    {
        case ESP_RST_UNKNOWN:
            return "UNKNOWN";

        case ESP_RST_POWERON:
            return "POWERON";

        case ESP_RST_EXT:
            return "EXTERNAL";

        case ESP_RST_SW:
            return "SOFTWARE";

        case ESP_RST_PANIC:
            return "PANIC";

        case ESP_RST_INT_WDT:
            return "INT_WDT";

        case ESP_RST_TASK_WDT:
            return "TASK_WDT";

        case ESP_RST_WDT:
            return "WDT";

        case ESP_RST_DEEPSLEEP:
            return "DEEPSLEEP";

        case ESP_RST_BROWNOUT:
            return "BROWNOUT";

        case ESP_RST_SDIO:
            return "SDIO";

        default:
            return "OTHER";
    }
}


// ============================================================
// COMPLETE REPORT
// ============================================================

void runReconnaissance()
{
    Serial.println();
    Serial.println("========================================================================");
    Serial.println("ESP32 SRAM MEMORY RECONNAISSANCE");
    Serial.println("========================================================================");

    Serial.printf(
        "Chip        : %s\n",
        ESP.getChipModel()
    );

    Serial.printf(
        "Revision    : %d\n",
        ESP.getChipRevision()
    );

    Serial.printf(
        "Reset       : %s\n",
        resetReasonName(
            esp_reset_reason()
        )
    );

    printBasicHeapInfo();

    printSOCMemoryRegions();

    printCapabilities();

    printContiguousTests();

    print200KBAnalysis();

    Serial.println();
    Serial.println("========================================================================");
    Serial.println("RECONNAISSANCE COMPLETE");
    Serial.println("========================================================================");

    Serial.println("READY");
}


// ============================================================
// SETUP
// ============================================================

void setup()
{
    Serial.begin(115200);

    delay(1500);

    runReconnaissance();
}


// ============================================================
// LOOP
// ============================================================

void loop()
{
    if (Serial.available())
    {
        char command =
            Serial.read();

        if (command == 'R' || command == 'r')
        {
            Serial.println("RESTARTING");
            Serial.flush();

            delay(100);

            ESP.restart();
        }

        else if (command == 'M' || command == 'm')
        {
            runReconnaissance();
        }

        else if (command == 'H' || command == 'h')
        {
            Serial.println();
            Serial.println("Commands:");
            Serial.println("  M = memory reconnaissance");
            Serial.println("  R = software restart");
            Serial.println("  H = help");
            Serial.println();
            Serial.println("READY");
        }
    }

    delay(1);
}