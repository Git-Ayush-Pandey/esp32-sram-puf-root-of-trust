from __future__ import annotations

import json
from pathlib import Path


class DeviceRegistry:
    def __init__(self, path: Path, max_devices: int = 10):
        self.path = path
        self.max_devices = max_devices
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self):
        if not self.path.exists():
            return {"version": 1, "devices": {}}
        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if "devices" not in data:
            data["devices"] = {}
        return data

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, sort_keys=True)
        tmp.replace(self.path)

    @staticmethod
    def _normalize_mac(mac: str) -> str:
        return mac.strip().upper().replace("-", ":").replace(".", ":")

    def identify(self, mac: str, requested_device: str | None = None) -> tuple[str, bool]:
        """
        Identify or register a device by its eFuse MAC address.
        Returns a tuple: (device_id, is_new_registration).
        """
        import time

        mac = self._normalize_mac(mac)
        existing = self._data["devices"].get(mac)

        if existing and existing.get("device_id"):
            existing_id = existing["device_id"]
            if requested_device and requested_device != existing_id:
                raise ValueError(
                    f"Hardware MAC {mac} is already registered as '{existing_id}', "
                    f"but requested '{requested_device}'. Refusing to misidentify board."
                )
            return existing_id, False

        # New MAC registration
        if requested_device:
            for known_mac, info in self._data["devices"].items():
                if info.get("device_id") == requested_device and known_mac != mac:
                    raise ValueError(
                        f"Device ID '{requested_device}' is already assigned to MAC {known_mac}; "
                        f"refusing to merge two physical boards."
                    )
            device_id = requested_device
        else:
            used = {
                info.get("device_id")
                for info in self._data["devices"].values()
                if info.get("device_id")
            }
            n = 1
            while f"device_{n:02d}" in used:
                n += 1

            if n > self.max_devices:
                raise RuntimeError(
                    f"Cannot register new device: limit of {self.max_devices} devices reached."
                )

            device_id = f"device_{n:02d}"

        self._data["devices"][mac] = {
            "device_id": device_id,
            "first_seen_unix": time.time(),
        }
        self.save()
        return device_id, True

    def get_device(self, mac: str) -> str | None:
        mac = self._normalize_mac(mac)
        info = self._data["devices"].get(mac)
        return info.get("device_id") if info else None
