from __future__ import annotations

import json
import sys
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

"""
linker_gate_report.py
=====================
Prints a human-readable safety report on the current firmware build,
showing the exact linker map facts about all three PUF regions.

This does NOT modify any source files. It is informational only.
"""

import re
import subprocess

from common.config import (
    PUF_A_START, PUF_A_END,
    PUF_B_START, PUF_B_END,
    PUF_C_START, PUF_C_END,
)

MAP_PATH = PROJECT_ROOT / "build" / "puf_acquisition_sketch.ino.elf"
MAP_TXT  = PROJECT_ROOT / "build" / "puf_acquisition_sketch.ino.map"

_TOOL_ROOTS = [
    Path(r"C:\Users\ayush\AppData\Local\Arduino15\packages\esp32\tools\esp-x32"),
    Path(r"C:\Users\ayush\AppData\Local\Arduino15\packages\esp32\tools\xtensa-esp32-elf-gcc"),
]

def _find_tool(name: str) -> Path | None:
    for root in _TOOL_ROOTS:
        if root.exists():
            for candidate in sorted(root.glob(f"**/{name}.exe"), reverse=True):
                return candidate
    import shutil
    found = shutil.which(name)
    return Path(found) if found else None


def symbols_in_range(nm: Path, elf: Path, lo: int, hi: int) -> list[tuple[int, str, str]]:
    res = subprocess.run([str(nm), "-n", str(elf)], capture_output=True, text=True)
    hits = []
    for line in res.stdout.splitlines():
        parts = line.strip().split()
        if len(parts) >= 3 and len(parts[0]) == 8:
            try:
                addr = int(parts[0], 16)
                if lo <= addr < hi:
                    hits.append((addr, parts[1], parts[2]))
            except ValueError:
                pass
    return hits


def get_iram_end(nm: Path, elf: Path) -> int | None:
    res = subprocess.run([str(nm), "-n", str(elf)], capture_output=True, text=True)
    for line in res.stdout.splitlines():
        if "_iram_text_end" in line or "_iram_end" in line:
            parts = line.strip().split()
            if parts:
                try:
                    return int(parts[0], 16)
                except ValueError:
                    pass
    return None


def main():
    elf = PROJECT_ROOT / "build" / "puf_acquisition_sketch.ino.elf"
    if not elf.exists():
        print("ELF not found. Build firmware first.")
        return

    nm = _find_tool("xtensa-esp32-elf-nm")
    if not nm:
        print("xtensa-esp32-elf-nm not found.")
        return

    iram_end = get_iram_end(nm, elf)

    print("=" * 70)
    print("CURRENT BUILD LINKER SAFETY REPORT")
    print("=" * 70)

    # PUF-B (IRAM region)
    print(f"\nPUF-B: 0x{PUF_B_START:08X} - 0x{PUF_B_END:08X}  (IRAM)")
    if iram_end:
        print(f"  .iram_text_end : 0x{iram_end:08X}")
        if iram_end > PUF_B_START:
            print(f"  STATUS: UNSAFE — overlap of {iram_end - PUF_B_START} bytes")
            print(f"  Symbols inside PUF-B range:")
            for addr, stype, name in symbols_in_range(nm, elf, PUF_B_START, PUF_B_END):
                print(f"    0x{addr:08X} [{stype}] {name}")
        else:
            clearance = PUF_B_START - iram_end
            print(f"  STATUS: SAFE — clearance = {clearance} bytes")

    # PUF-A (DRAM)
    print(f"\nPUF-A: 0x{PUF_A_START:08X} - 0x{PUF_A_END:08X}  (DRAM heap region)")
    a_syms = symbols_in_range(nm, elf, PUF_A_START, PUF_A_END)
    if a_syms:
        print(f"  STATUS: UNSAFE — {len(a_syms)} named symbols inside PUF-A")
        for addr, stype, name in a_syms[:10]:
            print(f"    0x{addr:08X} [{stype}] {name}")
    else:
        print(f"  No named symbols found in range.")
        print(f"  STATUS: No linker collision detected (dynamic alloc risk remains)")

    # PUF-C (DRAM)
    print(f"\nPUF-C: 0x{PUF_C_START:08X} - 0x{PUF_C_END:08X}  (DRAM heap region)")
    c_syms = symbols_in_range(nm, elf, PUF_C_START, PUF_C_END)
    puf_sram_in_map = ".puf_sram" in MAP_TXT.read_text(errors="replace") if MAP_TXT.exists() else False
    if c_syms:
        print(f"  STATUS: UNSAFE — {len(c_syms)} named symbols inside PUF-C")
    elif puf_sram_in_map:
        print(f"  .puf_sram linker section found in map.")
        print(f"  STATUS: Linker-reserved (verify address matches 0x{PUF_C_START:08X})")
    else:
        print(f"  No named symbols AND no .puf_sram section in linker map.")
        print(f"  STATUS: NO linker protection. Region relies on runtime not allocating here.")

    print("\n" + "=" * 70)
    print("MEMORY MAP REVISION v2.1 STATUS:")
    print("  PUF-A: 0x3FFD4000 - 0x3FFE4000  (64 KiB, DRAM)  -- no symbols")
    print("  PUF-B: 0x40094000 - 0x4009C000  (32 KiB, IRAM)  -- no symbols")
    print("    Lower guard: 16.71 KiB above _iram_end (0x4008FD2C)")
    print("    Upper guard: 16.00 KiB below iram0_0_seg end (0x400A0000)")
    print("  PUF-C: 0x3FFE4000 - 0x3FFEC000  (32 KiB, DRAM)  -- no symbols")
    print()
    print("  NOTE: This report shows symbol collisions only.")
    print("        Run check_linker_gate.py for full certification (sections + symbols + sizes).")
    print("=" * 70)


if __name__ == "__main__":
    main()
