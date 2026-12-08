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