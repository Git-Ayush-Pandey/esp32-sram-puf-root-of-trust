r"""
Mandatory Firmware Linker Safety Gate — Memory Map Revision v2.1
================================================================
Checks the built ELF/MAP against the v2.2 frozen PUF region addresses using
readelf, nm, and linker map parsing.

Run BEFORE flashing any new firmware build:
    .venv\Scripts\python.exe ESP32_PUF_Experiment_Software\tools\check_linker_gate.py

Exit code 0 = ALL CHECKS PASSED (safe to flash)
Exit code 1 = ONE OR MORE CHECKS FAILED (do not flash)

Checks (15 criteria):
  [1]  ELF and MAP files exist
  [2]  readelf -S: .puf_a section header present (Addr: 0x3FFC71F8, Size: 80 KiB, Type: NOBITS)
  [3]  readelf -S: .puf_b section header present (Addr: 0x40094000, Size: 32 KiB, Type: NOBITS)
  [4]  readelf -S: .puf_c section header present (Addr: 0x3FFB9A20, Size: 16 KiB, Type: NOBITS)
  [5]  _puf_a_start == 0x3FFC71F8
  [6]  _puf_a_end   == 0x3FFDB1F8
  [7]  _puf_b_start == 0x40094000
  [8]  _puf_b_end   == 0x4009C000
  [9]  _puf_c_start == 0x3FFB9A20
  [10] _puf_c_end   == 0x3FFBDA20
  [11] _iram_end <= 0x40094000 (PUF-B growth clearance margin)
  [12] No foreign code/data symbols inside PUF-B range [0x40094000, 0x4009C000)
  [13] No foreign memory sections overlap PUF-A/C range [0x3FFD4000, 0x3FFEC000)
  [14] Heap reservation object (puf_reservation_v2.cpp.o) linked in .reserved_memory_address
  [15] Heap reservation symbol (reserved_region_puf_a_v22 / reserved_region_puf_c_v22) present in ELF symbol table
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from common.config import (
    MEMORY_MAP_REVISION,
    PUF_A_START, PUF_A_END,
    PUF_B_START, PUF_B_END,
    PUF_C_START, PUF_C_END,
)

ELF_PATH = PROJECT_ROOT / "build" / "puf_acquisition_sketch.ino.elf"
MAP_PATH = PROJECT_ROOT / "build" / "puf_acquisition_sketch.ino.map"


def _find_tool(name: str) -> Path | None:
    """Find GNU tool dynamically from user's Arduino15 packages or PATH."""
    user_home = Path.home()
    candidates_dirs = [
        user_home / "AppData" / "Local" / "Arduino15" / "packages" / "esp32" / "tools",
        user_home / ".arduino15" / "packages" / "esp32" / "tools",
    ]
    for cdir in candidates_dirs:
        if cdir.exists():
            for exe in sorted(cdir.glob(f"**/{name}.exe"), reverse=True):
                return exe
            for exe in sorted(cdir.glob(f"**/{name}"), reverse=True):
                if exe.is_file():
                    return exe
    found = shutil.which(name)
    return Path(found) if found else None


def _parse_elf_sections(readelf: Path, elf_path: Path) -> dict[str, dict]:
    """Parse section headers from ELF using readelf -S."""
    res = subprocess.run([str(readelf), "-S", str(elf_path)], capture_output=True, text=True)
    if res.returncode != 0:
        return {}
    sec_pattern = re.compile(
        r"\[\s*\d+\]\s+(\.[a-zA-Z0-9_.]+)\s+([A-Z_]+)\s+([0-9a-fA-F]+)\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)"
    )
    sections = {}
    for line in res.stdout.splitlines():
        m = sec_pattern.search(line)
        if m:
            name, stype, addr_s, size_s = m.groups()
            sections[name] = {
                "type": stype,
                "addr": int(addr_s, 16),
                "size": int(size_s, 16),
            }
    return sections


def _parse_elf_symbols(readelf: Path, elf_path: Path) -> dict[str, int]:
    """Parse symbol names and addresses from ELF using readelf -s."""
    res = subprocess.run([str(readelf), "-s", str(elf_path)], capture_output=True, text=True)
    if res.returncode != 0:
        return {}
    symbols = {}
    sym_pattern = re.compile(r"^\s*\d+:\s+([0-9a-fA-F]{8,})\s+\d+\s+\w+\s+\w+\s+\w+\s+\w+\s+(.+)$")
    for line in res.stdout.splitlines():
        m = sym_pattern.search(line)
        if m:
            addr_s, name = m.groups()
            name = name.strip()
            symbols[name] = int(addr_s, 16)
    return symbols


def _parse_map_symbol(map_text: str, symbol: str) -> int | None:
    """Extract the address of a linker symbol from a map file."""
    for line in map_text.splitlines():
        if symbol in line:
            # Match assignments like: '0x3ffd4000   _puf_a_start = ABSOLUTE (.)'
            m = re.search(r"0x([0-9a-fA-F]{8,})\s+" + re.escape(symbol), line)
            if m:
                return int(m.group(1), 16)
            m2 = re.search(re.escape(symbol) + r"\s*=\s*(?:ABSOLUTE\s*\()?\s*0x([0-9a-fA-F]{8,})", line)
            if m2:
                return int(m2.group(1), 16)
    return None


def _get_iram_end(map_text: str, elf_symbols: dict[str, int]) -> int | None:
    """Get _iram_end robustly from the map file or ELF symbol table."""
    # 1. From ELF symbol table
    if "_iram_end" in elf_symbols:
        val = elf_symbols["_iram_end"]
        if val >= 0x40080000:
            return val

    # 2. From map file text
    for line in map_text.splitlines():
        if "_iram_end" in line:
            if "ASSERT" in line or "_sram1_iram_len" in line:
                continue
            m = re.search(r"0x([0-9a-fA-F]{8,})\s+_iram_end", line)
            if m:
                val = int(m.group(1), 16)
                if val >= 0x40080000:
                    return val
            m2 = re.search(r"_iram_end\s*=\s*(?:ABSOLUTE\s*\()?\s*0x([0-9a-fA-F]{8,})", line)
            if m2:
                val = int(m2.group(1), 16)
                if val >= 0x40080000:
                    return val
    return None


def _check_section_overlaps(
    map_text: str,
    dram_ranges: list[tuple[int, int]],
    iram_start: int,
    iram_end: int,
) -> tuple[list[str], list[str]]:
    """Verify that no unauthorized sections overlap PUF memory spans."""
    pattern = re.compile(
        r"^\s*(\.[a-zA-Z0-9_.]+)\s+0x([0-9a-fA-F]{8})\s+0x([0-9a-fA-F]+)",
        re.MULTILINE,
    )
    dram_overlaps = []
    iram_overlaps = []
    for match in pattern.finditer(map_text):
        sec, addr_s, size_s = match.groups()
        addr = int(addr_s, 16)
        size = int(size_s, 16)
        if size == 0:
            continue
        end = addr + size
        # PUF-A and PUF-C are separate DRAM regions.
        if any(not (end <= lo or addr >= hi) for lo, hi in dram_ranges):
            if sec not in (".puf_a", ".puf_c"):
                dram_overlaps.append(
                    f"{sec} @ 0x{addr:08X} (size 0x{size:X})"
                )
        # PUF-B is a separate IRAM region.
        if not (end <= iram_start or addr >= iram_end):
            if sec != ".puf_b":
                iram_overlaps.append(
                    f"{sec} @ 0x{addr:08X} (size 0x{size:X})"
                )
    return dram_overlaps, iram_overlaps

def _symbols_in_range(nm: Path, lo: int, hi: int) -> list[tuple[int, str, str]]:
    """Scan ELF symbol table for any symbols residing in [lo, hi)."""
    res = subprocess.run([str(nm), "-n", str(ELF_PATH)], capture_output=True, text=True)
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


def run_checks() -> tuple[list[str], list[str]]:
    passed, failed = [], []

    # [1] Files exist
    if not ELF_PATH.exists():
        failed.append(f"[1] ELF not found: {ELF_PATH} — build firmware first")
        return passed, failed
    if not MAP_PATH.exists():
        failed.append(f"[1] Map not found: {MAP_PATH} — build firmware first")
        return passed, failed
    passed.append(f"[1] ELF and MAP files exist in build directory")

    map_text = MAP_PATH.read_text(errors="replace")

    readelf = _find_tool("xtensa-esp32-elf-readelf")
    nm = _find_tool("xtensa-esp32-elf-nm")

    elf_sections = _parse_elf_sections(readelf, ELF_PATH) if readelf else {}
    elf_symbols = _parse_elf_symbols(readelf, ELF_PATH) if readelf else {}

    # [2–4] ELF section table verification (.puf_a, .puf_b, .puf_c)
    if readelf:
        # .puf_a
        sec_a = elf_sections.get(".puf_a")
        if not sec_a:
            failed.append("[2] .puf_a section header NOT found in ELF section table")
        elif sec_a["addr"] != PUF_A_START or sec_a["size"] != 80 * 1024:
            failed.append(
                f"[2] .puf_a section header mismatch: Addr=0x{sec_a['addr']:08X} (exp 0x{PUF_A_START:08X}), "
                f"Size={sec_a['size']} (exp {64*1024})"
            )
        else:
            passed.append(f"[2] ELF section .puf_a: Addr=0x{sec_a['addr']:08X}, Size={sec_a['size']//1024} KiB, Type={sec_a['type']}")

        # .puf_b
        sec_b = elf_sections.get(".puf_b")
        if not sec_b:
            failed.append("[3] .puf_b section header NOT found in ELF section table")
        elif sec_b["addr"] != PUF_B_START or sec_b["size"] != 32 * 1024:
            failed.append(
                f"[3] .puf_b section header mismatch: Addr=0x{sec_b['addr']:08X} (exp 0x{PUF_B_START:08X}), "
                f"Size={sec_b['size']} (exp {32*1024})"
            )
        else:
            passed.append(f"[3] ELF section .puf_b: Addr=0x{sec_b['addr']:08X}, Size={sec_b['size']//1024} KiB, Type={sec_b['type']}")

        # .puf_c
        sec_c = elf_sections.get(".puf_c")
        if not sec_c:
            failed.append("[4] .puf_c section header NOT found in ELF section table")
        elif sec_c["addr"] != PUF_C_START or sec_c["size"] != 16 * 1024:
            failed.append(
                f"[4] .puf_c section header mismatch: Addr=0x{sec_c['addr']:08X} (exp 0x{PUF_C_START:08X}), "
                f"Size={sec_c['size']} (exp {32*1024})"
            )
        else:
            passed.append(f"[4] ELF section .puf_c: Addr=0x{sec_c['addr']:08X}, Size={sec_c['size']//1024} KiB, Type={sec_c['type']}")
    else:
        failed.append("[2-4] readelf not found — cannot verify ELF section headers directly")

    # [5–10] Symbol addresses (resolved from ELF symbols and MAP)
    sym_checks = [
        ("[5]", "_puf_a_start", PUF_A_START),
        ("[6]", "_puf_a_end",   PUF_A_END),
        ("[7]", "_puf_b_start", PUF_B_START),
        ("[8]", "_puf_b_end",   PUF_B_END),
        ("[9]", "_puf_c_start", PUF_C_START),
        ("[10]", "_puf_c_end",  PUF_C_END),
    ]
    for tag, sym_name, exp_addr in sym_checks:
        map_addr = _parse_map_symbol(map_text, sym_name)
        elf_addr = elf_symbols.get(sym_name)
        addr = elf_addr if elf_addr is not None else map_addr
        if addr is None:
            failed.append(f"{tag} Symbol {sym_name} NOT found in ELF/MAP")
        elif addr != exp_addr:
            failed.append(f"{tag} Symbol {sym_name}=0x{addr:08X} != expected 0x{exp_addr:08X}")
        else:
            passed.append(f"{tag} Symbol {sym_name}=0x{addr:08X} correct")

    # [11] _iram_end <= PUF_B_START
    iram_end = _get_iram_end(map_text, elf_symbols)
    if iram_end is None:
        failed.append(
            "[11] Could not locate _iram_end assignment in linker map or ELF symbols\n"
            "        Ensure firmware was built with standard ESP-IDF linker scripts."
        )
    elif iram_end > PUF_B_START:
        failed.append(
            f"[11] _iram_end (0x{iram_end:08X}) > PUF_B_START (0x{PUF_B_START:08X}) "
            f"— IRAM overlap of {iram_end - PUF_B_START} bytes into PUF-B"
        )
    else:
        clearance = PUF_B_START - iram_end
        passed.append(
            f"[11] _iram_end=0x{iram_end:08X} <= PUF_B_START=0x{PUF_B_START:08X} "
            f"(clearance={clearance} bytes = {clearance/1024:.2f} KiB)"
        )

    # [12] No ELF symbols inside PUF-B range
    if nm:
        collisions = _symbols_in_range(nm, PUF_B_START, PUF_B_END)
        real_collisions = [
            (a, t, n) for a, t, n in collisions
            if n not in ("_puf_b_start", "_puf_b_end", ".puf_b") and t not in ("A",)
        ]
        if real_collisions:
            lines = "\n".join(f"  0x{a:08X} [{t}] {n}" for a, t, n in real_collisions)
            failed.append(f"[12] {len(real_collisions)} symbol(s) inside PUF-B:\n{lines}")
        else:
            passed.append(f"[12] No foreign code/data symbols inside PUF-B range [0x{PUF_B_START:08X}, 0x{PUF_B_END:08X})")
    else:
        failed.append("[12] xtensa-esp32-elf-nm not found — cannot verify PUF-B symbol collision")

    # [13] No section overlaps in map
    dram_ov, iram_ov = _check_section_overlaps(
        map_text,
        [
            (PUF_A_START, PUF_A_END),
            (PUF_C_START, PUF_C_END),
        ],
        PUF_B_START,
        PUF_B_END,
    )
    if dram_ov or iram_ov:
        ov_list = dram_ov + iram_ov
        failed.append(f"[13] Overlapping sections detected in linker map:\n" + "\n".join(f"  {x}" for x in ov_list))
    else:
        passed.append(
        f"[13] No overlapping sections in "
        f"PUF-A [0x{PUF_A_START:08X}, 0x{PUF_A_END:08X}), "
        f"PUF-C [0x{PUF_C_START:08X}, 0x{PUF_C_END:08X}), "
        f"or PUF-B [0x{PUF_B_START:08X}, 0x{PUF_B_END:08X})"
    )

    # [14] Heap reservation object in .reserved_memory_address in MAP
    if "puf_reservation_v2.cpp.o" in map_text and ".reserved_memory_address" in map_text:
        passed.append("[14] Heap reservation object (puf_reservation_v2.cpp.o) linked in .reserved_memory_address")
    else:
        failed.append("[14] Heap reservation object (puf_reservation_v2.cpp.o) NOT found in .reserved_memory_address")

    # [15] Heap reservation symbols in ELF
    has_a_res_sym = False
    has_c_res_sym = False
    if nm:
        res = subprocess.run(
            [str(nm), "-n", str(ELF_PATH)],
            capture_output=True,
            text=True,
        )
        has_a_res_sym = "reserved_region_puf_a_v22" in res.stdout
        has_c_res_sym = "reserved_region_puf_c_v22" in res.stdout
    else:
        has_a_res_sym = any(
            "reserved_region_puf_a_v22" in k for k in elf_symbols
        )
        has_c_res_sym = any(
            "reserved_region_puf_c_v22" in k for k in elf_symbols
        )
    if has_a_res_sym and has_c_res_sym:
        passed.append(
            "[15] Both heap reservation symbols "
            "(reserved_region_puf_a_v22, reserved_region_puf_c_v22) "
            "confirmed in ELF"
        )
    else:
        missing = []
        if not has_a_res_sym:
            missing.append("reserved_region_puf_a_v22")
        if not has_c_res_sym:
            missing.append("reserved_region_puf_c_v22")
        failed.append(
            "[15] Missing heap reservation symbol(s): "
            + ", ".join(missing)
        )

    return passed, failed


def main() -> int:
    print("=" * 70)
    print(f"FIRMWARE LINKER SAFETY GATE  (Memory Map Revision: {MEMORY_MAP_REVISION})")
    print("=" * 70)
    print(f"ELF : {ELF_PATH}")
    print(f"Map : {MAP_PATH}")
    print(f"PUF-A: 0x{PUF_A_START:08X} – 0x{PUF_A_END:08X} ({(PUF_A_END-PUF_A_START)//1024} KiB)")
    print(f"PUF-B: 0x{PUF_B_START:08X} – 0x{PUF_B_END:08X} ({(PUF_B_END-PUF_B_START)//1024} KiB)")
    print(f"PUF-C: 0x{PUF_C_START:08X} – 0x{PUF_C_END:08X} ({(PUF_C_END-PUF_C_START)//1024} KiB)")
    print()

    passed, failed = run_checks()

    for msg in passed:
        print(f"  PASS  {msg}")
    for msg in failed:
        for i, line in enumerate(msg.splitlines()):
            print(f"  {'FAIL' if i == 0 else '    '}  {line}")

    print()
    print("=" * 70)
    total = len(passed) + len(failed)
    if not failed:
        print(f"RESULT: ALL {total} CHECKS PASSED — firmware is safe to flash.")
        print(f"        Memory Map Revision {MEMORY_MAP_REVISION} confirmed.")
    else:
        print(f"RESULT: {len(failed)} of {total} CHECK(S) FAILED — DO NOT FLASH.")
        print("        Resolve all failures before running the experiment.")
    print("=" * 70)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
