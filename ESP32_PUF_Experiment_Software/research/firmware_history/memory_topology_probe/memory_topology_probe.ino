#include <Arduino.h>

extern "C" {
    extern char _data_start;
    extern char _bss_start;
    extern char _bss_end;
    extern char _heap_start;
    extern char _heap_end;
    extern char _iram_start;
    extern char _iram_end;
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.printf("DATA  : 0x%08X\n", (unsigned)&_data_start);
    Serial.printf("BSS   : 0x%08X - 0x%08X\n",
                  (unsigned)&_bss_start,
                  (unsigned)&_bss_end);
    Serial.printf("HEAP  : 0x%08X - 0x%08X\n",
                  (unsigned)&_heap_start,
                  (unsigned)&_heap_end);
    Serial.printf("IRAM  : 0x%08X - 0x%08X\n",
                  (unsigned)&_iram_start,
                  (unsigned)&_iram_end);
}

void loop() {
    delay(1000);
}