r"""
build_firmware.py — Automated ESP32 PUF Firmware Build & Linker Gate Verification
==================================================================================
Performs a clean build of the reference acquisition firmware with the v2.1 linker
script properly injected into the final xtensa-esp32-elf-g++ link command via
compiler.c.elf.extra_flags.

Verifies that:
  1. The build log contains the linker script in the final xtensa-esp32-elf-g++ invocation.
  2. All 11+ safety gate criteria in check_linker_gate.py are validated against the resulting ELF and MAP.

Usage:
    .venv\Scripts\python.exe ESP32_PUF_Experiment_Software\tools\build_firmware.py
"""

from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOFTWARE_ROOT.parent
SKETCH_DIR = SOFTWARE_ROOT / "firmware_reference" / "puf_acquisition_sketch"
BUILD_DIR = PROJECT_ROOT / "build"
LD_SCRIPT = SKETCH_DIR / "puf_sram_v2.ld"
VERBOSE_LOG = BUILD_DIR / "build_verbose.log"


def get_short_path(path: Path) -> str:
    """Return the Windows 8.3 short path to avoid space issues in linker arguments."""
    p_str = str(path.resolve())
    if sys.platform != "win32":
        return p_str
    buf = ctypes.create_unicode_buffer(1024)
    res = ctypes.windll.kernel32.GetShortPathNameW(p_str, buf, 1024)
    if res == 0:
        err = ctypes.GetLastError()
        raise RuntimeError(
            f"Failed to resolve Windows 8.3 short path for '{p_str}'. Error code: {err}"
        )
    return buf.value.replace("\\", "/")


def find_arduino_cli() -> Path:
    """Find arduino-cli.exe dynamically without hardcoded usernames."""
    user_home = Path.home()
    prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    prog_files_x86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    local_app = Path(os.environ.get("LOCALAPPDATA", str(user_home / "AppData" / "Local")))

    candidates = [
        local_app / "Programs" / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        local_app / "Arduino15" / "bin" / "arduino-cli.exe",
        prog_files / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        prog_files_x86 / "Arduino IDE" / "resources" / "app" / "lib" / "backend" / "resources" / "arduino-cli.exe",
        user_home / ".arduino15" / "bin" / "arduino-cli.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    which_cli = shutil.which("arduino-cli")
    if which_cli:
        return Path(which_cli)
    raise FileNotFoundError("arduino-cli executable could not be found.")


def clean_build_dir(build_dir: Path) -> None:
    """Deterministically clean the build directory to ensure genuine clean builds."""
    if build_dir.exists():
        for item in build_dir.iterdir():
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
            except Exception as e:
                print(f"[WARN] Could not clean {item}: {e}")
    else:
        build_dir.mkdir(parents=True, exist_ok=True)


def verify_final_link_command(log_text: str, ld_script_path: Path) -> str:
    """Verify that the final link command in build_verbose.log contains the linker script."""
    link_line = None
    for line in log_text.splitlines():
        if "xtensa-esp32-elf-g++" in line and "puf_acquisition_sketch.ino.elf" in line:
            link_line = line.strip()

    if not link_line:
        # Fallback: search for any xtensa-esp32-elf-g++ line with -o
        for line in log_text.splitlines():
            if "xtensa-esp32-elf-g++" in line and "-o" in line:
                link_line = line.strip()

    if not link_line:
        raise RuntimeError(
            "Final link command (xtensa-esp32-elf-g++) was not found in the build log."
        )

    # Check for -Wl,-T and the linker script name (or its 8.3 short name)
    has_wl_t = "-Wl,-T" in link_line
    ld_name = ld_script_path.name.lower()
    has_ld_name = ld_name in link_line.lower() or "puf_sr~1.ld" in link_line.lower()

    if not (has_wl_t and has_ld_name):
        raise RuntimeError(
            f"Final link command did not include the required linker script!\n"
            f"Command: {link_line}\n"
            f"Expected: -Wl,-T containing {ld_script_path.name}"
        )

    return link_line


def main() -> int:
    cli = find_arduino_cli()
    print("=" * 70)
    print("ESP32 SRAM-PUF FIRMWARE BUILDER (Memory Map Revision v2.1)")
    print("=" * 70)
    print(f"arduino-cli : {cli}")
    print(f"Sketch dir  : {SKETCH_DIR}")
    print(f"Build dir   : {BUILD_DIR}")
    print(f"Linker ld   : {LD_SCRIPT}")

    if not LD_SCRIPT.exists():
        print(f"[ERROR] Linker script not found at {LD_SCRIPT}")
        return 1

    short_ld = get_short_path(LD_SCRIPT)
    print(f"Linker flag : -Wl,-T,{short_ld}")
    print("=" * 70)

    print("\n[CLEAN] Cleaning build directory for deterministic build...")
    clean_build_dir(BUILD_DIR)

    cmd = [
        str(cli),
        "compile",
        "--fqbn", "esp32:esp32:esp32",
        "--build-path", str(BUILD_DIR),
        "--build-property", f"compiler.c.elf.extra_flags=-Wl,-T,{short_ld}",
        "--clean",
        "--verbose",
        str(SKETCH_DIR),
    ]

    print("\nRunning compilation (clean + verbose)...")
    res = subprocess.run(cmd, capture_output=True, text=True)

    full_output = f"STDOUT:\n{res.stdout}\n\nSTDERR:\n{res.stderr}"
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    VERBOSE_LOG.write_text(full_output, encoding="utf-8")
    print(f"Build log saved to: {VERBOSE_LOG}")

    if res.returncode != 0:
        print("\n[ERROR] Compilation failed:")
        print(res.stdout)
        print(res.stderr)
        return res.returncode

    print("\n[SUCCESS] Compilation completed.")

    # Verify that the linker script is actually present in the final link command
    print("\n[VERIFY] Inspecting build_verbose.log for final linker command...")
    try:
        final_link_cmd = verify_final_link_command(full_output, LD_SCRIPT)
        print("\nFINAL LINKER COMMAND:")
        print(final_link_cmd)
        print("\nLINKER SCRIPT IN FINAL LINK: YES")
    except Exception as e:
        print(f"\n[FAIL] {e}")
        return 1

    # Run check_linker_gate.py
    gate_script = SOFTWARE_ROOT / "tools" / "check_linker_gate.py"
    print("\nRunning Linker Safety Gate Verification...")
    gate_res = subprocess.run([sys.executable, str(gate_script)], text=True)
    return gate_res.returncode


if __name__ == "__main__":
    sys.exit(main())

