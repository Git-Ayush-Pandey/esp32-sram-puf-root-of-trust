"""Unified test runner for C firmware tests and all Python unit + end-to-end integration tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED_PY = str(ROOT / "shared-protocol" / "python")
if SHARED_PY not in sys.path:
    sys.path.insert(0, SHARED_PY)

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(ROOT)


def main() -> int:
    print("1. Compiling & running ESP32 C tests...")
    c_res = subprocess.run(["make", "-C", str(ROOT / "esp32-authenticator" / "tests"), "test"], check=False)
    if c_res.returncode != 0:
        return c_res.returncode

    print("\n2. Running IDP Server & Security unit tests...")
    r_idp = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "idp-server" / "tests"), "-v"],
        check=False,
    )
    if r_idp.returncode != 0:
        return r_idp.returncode

    print("\n3. Running Local Authenticator & End-to-End integration tests (Compiled C Virtual Simulator, no USB hardware)...")
    r_la = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "local-authenticator" / "tests"), "-v"],
        check=False,
    )
    return r_la.returncode


if __name__ == "__main__":
    raise SystemExit(main())
