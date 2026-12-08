MEMORY
{
  puf_a_mem (rw) : ORIGIN = 0x3FFC71F8, LENGTH = 80K
  puf_c_mem (rw) : ORIGIN = 0x3FFB9A20, LENGTH = 16K
}

SECTIONS
{
  .puf_a (NOLOAD) :
  {
    _puf_a_start = ABSOLUTE(.);
    . += 80K;
    _puf_a_end = ABSOLUTE(.);
  } > puf_a_mem

  .puf_c (NOLOAD) :
  {
    _puf_c_start = ABSOLUTE(.);
    . += 16K;
    _puf_c_end = ABSOLUTE(.);
  } > puf_c_mem
}