"""Install Chrome Native Messaging host manifest for BTP3 Local Authenticator."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Register Chrome Native Messaging host manifest")
    parser.add_argument("--extension-id", required=True, help="Chrome extension ID (32-char ID from chrome://extensions)")
    args = parser.parse_args()

    wrapper = ROOT / "scripts" / "btp3_native_host.sh"
    wrapper.write_text(
        f"#!/usr/bin/env bash\nexec \"{ROOT / '.venv' / 'bin' / 'python'}\" \"{ROOT / 'local-authenticator' / 'app' / 'main.py'}\" \"$@\"\n",
        encoding="utf-8",
    )
    os.chmod(wrapper, 0o755)

    manifest = {
        "name": "org.btp3.puf_authenticator",
        "description": "BTP3 SRAM-PUF Local Authenticator Native Messaging Host",
        "path": str(wrapper),
        "type": "stdio",
        "allowed_origins": [f"chrome-extension://{args.extension_id}/"],
    }

    if sys.platform == "darwin":
        target_dir = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / "NativeMessagingHosts"
    else:
        target_dir = Path.home() / ".config" / "google-chrome" / "NativeMessagingHosts"
    target_dir.mkdir(parents=True, exist_ok=True)
    out_file = target_dir / "org.btp3.puf_authenticator.json"
    out_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Installed Native Messaging host manifest at {out_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
