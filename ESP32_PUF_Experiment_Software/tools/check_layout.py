from __future__ import annotations

import sys
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from common.config import (
    PUF_A_START,
    PUF_A_END,
    PUF_B_START,
    PUF_B_END,
    PUF_C_START,
    PUF_C_END,
    TOTAL_PUF_SIZE,
)

regions = [
    ("A", PUF_A_START, PUF_A_END),
    ("B", PUF_B_START, PUF_B_END),
    ("C", PUF_C_START, PUF_C_END),
]

for name, start, end in regions:
    print(f"Region {name}: 0x{start:08X} - 0x{end:08X} = {end - start:,} bytes")

for i, (n1, s1, e1) in enumerate(regions):
    for n2, s2, e2 in regions[i + 1 :]:
        if max(s1, s2) < min(e1, e2):
            raise SystemExit(f"OVERLAP ERROR: {n1}/{n2}")

print(f"Total PUF payload: {TOTAL_PUF_SIZE:,} bytes (128 KiB)")
print("Fixed memory map check: PASS")
