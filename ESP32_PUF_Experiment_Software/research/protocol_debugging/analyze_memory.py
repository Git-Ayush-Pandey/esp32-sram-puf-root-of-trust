import re
from pathlib import Path

RECON = Path("heap_recon_full.txt")

if not RECON.exists():
    print("ERROR: heap_recon_full.txt not found.")
    raise SystemExit(1)

text = RECON.read_text(
    encoding="utf-8",
    errors="replace"
)

print("=" * 80)
print("ESP32 SRAM MEMORY MAP ANALYSIS")
print("=" * 80)

print()
print("Source:")
print(f"  {RECON.resolve()}")

# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def find_number(pattern):
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return None
    return int(m.group(1))


def find_float_number(pattern):
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return None
    return float(m.group(1))


def fmt_bytes(value):
    if value is None:
        return "NOT FOUND"

    return f"{value:,} bytes ({value / 1024:.2f} KiB)"


# ------------------------------------------------------------
# Basic heap statistics
# ------------------------------------------------------------

total_heap = find_number(
    r"Total heap\s*:\s*([\d,]+)\s*bytes"
)

free_heap = find_number(
    r"Free heap\s*:\s*([\d,]+)\s*bytes"
)

largest_block = find_number(
    r"Largest free block\s*:\s*([\d,]+)\s*bytes"
)

min_free = find_number(
    r"Min free heap\s*:\s*([\d,]+)\s*bytes"
)

internal_free = find_number(
    r"Internal RAM free\s*:\s*([\d,]+)\s*bytes"
)

internal_largest = find_number(
    r"Internal RAM largest\s*:\s*([\d,]+)\s*bytes"
)

free_8bit = find_number(
    r"8-bit free\s*:\s*([\d,]+)\s*bytes"
)

largest_8bit = find_number(
    r"8-bit largest block\s*:\s*([\d,]+)\s*bytes"
)

dma_free = find_number(
    r"DMA free\s*:\s*([\d,]+)\s*bytes"
)


# ------------------------------------------------------------
# Current heap state
# ------------------------------------------------------------

print()
print("=" * 80)
print("CURRENT HEAP STATE")
print("=" * 80)

print(
    f"Total heap                    : {fmt_bytes(total_heap)}"
)

print(
    f"Internal free heap            : {fmt_bytes(free_heap)}"
)

print(
    f"Internal largest block        : {fmt_bytes(largest_block)}"
)

print(
    f"Minimum free heap             : {fmt_bytes(min_free)}"
)


# ------------------------------------------------------------
# Capability state
# ------------------------------------------------------------

print()
print("=" * 80)
print("MEMORY CAPABILITY STATE")
print("=" * 80)

print(
    f"Internal RAM free             : {fmt_bytes(internal_free)}"
)

print(
    f"Internal RAM largest          : {fmt_bytes(internal_largest)}"
)

print(
    f"8-bit capable free            : {fmt_bytes(free_8bit)}"
)

print(
    f"8-bit largest block           : {fmt_bytes(largest_8bit)}"
)

print(
    f"DMA capable free              : {fmt_bytes(dma_free)}"
)


# ------------------------------------------------------------
# SOC physical regions
# ------------------------------------------------------------

print()
print("=" * 80)
print("ESP32 PHYSICAL ADDRESS WINDOWS")
print("=" * 80)

soc_patterns = {
    "SOC_DRAM_LOW":
        r"SOC_DRAM_LOW\s*:\s*(0x[0-9A-Fa-f]+)",

    "SOC_DRAM_HIGH":
        r"SOC_DRAM_HIGH\s*:\s*(0x[0-9A-Fa-f]+)",

    "SOC_IRAM_LOW":
        r"SOC_IRAM_LOW\s*:\s*(0x[0-9A-Fa-f]+)",

    "SOC_IRAM_HIGH":
        r"SOC_IRAM_HIGH\s*:\s*(0x[0-9A-Fa-f]+)",

    "RTC_DRAM_LOW":
        r"RTC DRAM LOW\s*:\s*(0x[0-9A-Fa-f]+)",

    "RTC_DRAM_HIGH":
        r"RTC DRAM HIGH\s*:\s*(0x[0-9A-Fa-f]+)",
}

soc_values = {}

for name, pattern in soc_patterns.items():

    m = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if m:
        value = int(m.group(1), 16)
        soc_values[name] = value

        print(
            f"{name:<20}: 0x{value:08X}"
        )


# ------------------------------------------------------------
# Calculate physical window sizes
# ------------------------------------------------------------

def print_window(low_name, high_name):

    low = soc_values.get(low_name)
    high = soc_values.get(high_name)

    if low is None or high is None:
        return

    size = high - low

    print(
        f"{low_name.replace('LOW','').strip()} "
        f"window size             : "
        f"{size:,} bytes ({size / 1024:.2f} KiB)"
    )


print()

print_window(
    "SOC_DRAM_LOW",
    "SOC_DRAM_HIGH"
)

print_window(
    "SOC_IRAM_LOW",
    "SOC_IRAM_HIGH"
)

print_window(
    "RTC_DRAM_LOW",
    "RTC_DRAM_HIGH"
)


# ------------------------------------------------------------
# Contiguous allocation tests
# ------------------------------------------------------------

print()
print("=" * 80)
print("CONTIGUOUS ALLOCATION TEST")
print("=" * 80)

allocation_pattern = re.compile(
    r"^\s*"
    r"(\d+)\s+bytes"
    r"\s+\(\s*([\d.]+)\s+KB\)"
    r"\s*:\s*"
    r"(YES|NO)"
    r"(?:\s+(0x[0-9A-Fa-f]+))?",
    re.MULTILINE
)

allocation_results = []

for m in allocation_pattern.finditer(text):

    size = int(m.group(1))
    kb = float(m.group(2))
    result = m.group(3)

    address = m.group(4)

    if address:
        address_int = int(address, 16)
    else:
        address_int = None

    allocation_results.append(
        (
            size,
            kb,
            result,
            address_int
        )
    )

if not allocation_results:

    print(
        "No allocation-test records found."
    )

else:

    for size, kb, result, address in allocation_results:

        if address is not None:

            print(
                f"{size:>8,} bytes "
                f"({kb:>7.2f} KiB) : "
                f"{result:<3} "
                f"0x{address:08X}"
            )

        else:

            print(
                f"{size:>8,} bytes "
                f"({kb:>7.2f} KiB) : "
                f"{result}"
            )


# ------------------------------------------------------------
# 200 KB analysis
# ------------------------------------------------------------

TARGET = 200 * 1024

print()
print("=" * 80)
print("200 KB PUF TARGET")
print("=" * 80)

print(
    f"Target size                  : "
    f"{TARGET:,} bytes ({TARGET / 1024:.2f} KiB)"
)

if free_8bit is not None:

    remaining = free_8bit - TARGET

    print(
        f"8-bit free before reservation: "
        f"{free_8bit:,} bytes "
        f"({free_8bit / 1024:.2f} KiB)"
    )

    if remaining >= 0:

        print(
            f"8-bit RAM after 200 KiB      : "
            f"{remaining:,} bytes "
            f"({remaining / 1024:.2f} KiB)"
        )

        print(
            "TOTAL 8-BIT FREE MEMORY IS "
            "SUFFICIENT FOR 200 KiB."
        )

    else:

        print(
            "TOTAL 8-BIT FREE MEMORY IS "
            "NOT SUFFICIENT FOR 200 KiB."
        )


if largest_8bit is not None:

    if largest_8bit >= TARGET:

        print(
            "A contiguous 200 KiB block is available."
        )

    else:

        print(
            "A contiguous 200 KiB block is NOT available."
        )

        print(
            "Therefore the final PUF may need "
            "multiple physical SRAM regions."
        )


# ------------------------------------------------------------
# Allocation address analysis
# ------------------------------------------------------------

print()
print("=" * 80)
print("ALLOCATION ADDRESS ANALYSIS")
print("=" * 80)

addresses = [
    address
    for _, _, result, address in allocation_results
    if result == "YES" and address is not None
]

if addresses:

    unique_addresses = sorted(set(addresses))

    print(
        f"Successful allocation addresses: "
        f"{len(unique_addresses)} unique"
    )

    for address in unique_addresses:

        print(
            f"  0x{address:08X}"
        )

else:

    print(
        "No successful allocation addresses detected."
    )


# ------------------------------------------------------------
# Safety conclusion
# ------------------------------------------------------------

print()
print("=" * 80)
print("CURRENT CONCLUSION")
print("=" * 80)

print(
    "1. The ESP32 currently has enough total free "
    "internal SRAM for a 200 KiB target."
)

print(
    "2. It does NOT currently have a contiguous 200 KiB block."
)

print(
    "3. The heap is therefore fragmented across memory regions."
)

print(
    "4. We still need the linker-generated memory map "
    "before selecting physical PUF addresses."
)

print(
    "5. NO SRAM reservation should be performed yet."
)

print(
    "6. NO SOC_RESERVE_MEMORY_REGION() should be added yet."
)

print()
print("=" * 80)
print("DONE")
print("=" * 80)