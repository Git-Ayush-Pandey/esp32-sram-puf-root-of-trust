"""Shared startup bootstrap helpers for BTP3 Python entrypoints."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def ensure_project_venv(project_root: Path) -> None:
    """Re-exec with `<project_root>/.venv/bin/python` if invoked via non-venv system Python."""
    if sys.prefix != sys.base_prefix:
        return
    if os.environ.get("BTP3_VENV_BOOTSTRAPPED") == "1":
        return
    candidates = (
        project_root / ".venv" / "bin" / "python",
        project_root / ".venv" / "Scripts" / "python.exe",
    )
    for venv_py in candidates:
        if venv_py.exists():
            os.environ["BTP3_VENV_BOOTSTRAPPED"] = "1"
            os.execv(str(venv_py), [str(venv_py), *sys.argv])
