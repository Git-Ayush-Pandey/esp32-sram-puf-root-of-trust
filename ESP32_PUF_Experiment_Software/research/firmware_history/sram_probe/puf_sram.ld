/*
 * ESP32 SRAM PUF experimental carve-out
 *
 * This is a supplementary linker script.
 * It is inserted after .dram0.bss.
 *
 * IMPORTANT:
 * This only creates a linker section.
 * It does NOT by itself prove that the ESP32 heap excludes
 * the corresponding physical SRAM range.
 */

SECTIONS
{
    .puf_sram (NOLOAD) :
    {
        . = ALIGN(4);

        _puf_sram_start = ABSOLUTE(.);

        . += 16K;

        _puf_sram_end = ABSOLUTE(.);

        . = ALIGN(4);
    }
}

INSERT AFTER .dram0.bss;