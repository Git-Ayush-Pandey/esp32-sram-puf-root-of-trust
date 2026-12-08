"""Dynamic process manager for hot-plugging/unplugging compiled C ESP32 simulator instances."""

from __future__ import annotations

import os
import re
import subprocess
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from btp3_proto.puf_fe import PUF_SRAM_BYTES, puf_enroll
from btp3_proto.signatures import b64url_encode, public_key_from_pem, public_key_to_raw

_VALID_DEVICE_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{2,48}$")


@dataclass
class _VirtualSimSlot:
    port: str
    proc: subprocess.Popen[str]
    env_path: Path
    kind: str  # "demo" | "blank" | "enrolled" | "custom"
    initial_credential_id: str
    virtual_device_id: str = ""


class VirtualESP32Manager:
    """Thread-safe pool allowing the Portal UI to spawn, inspect, and unplug C ESP32 simulators live."""

    def __init__(
        self,
        *,
        root_dir: Path,
        data_dir: Path,
        idp,
        ks,
        lae_kid: str,
    ):
        self.root_dir = Path(root_dir)
        self.data_dir = Path(data_dir)
        self.idp = idp
        self.ks = ks
        self.lae_kid = lae_kid
        self._lock = threading.RLock()
        self._slots: dict[str, _VirtualSimSlot] = {}
        self._sim_bin = self.root_dir / "esp32-authenticator" / "build" / "esp32_sim"

    def _ensure_sim_binary(self) -> None:
        if not self._sim_bin.exists():
            subprocess.run(
                ["make", "-C", str(self.root_dir / "esp32-authenticator" / "tests"), "all"],
                check=True,
            )

    def _prune_dead_locked(self) -> None:
        dead = [p for p, s in self._slots.items() if s.proc.poll() is not None]
        for p in dead:
            slot = self._slots.pop(p)
            self._close_pipes(slot.proc)

    @staticmethod
    def _close_pipes(proc: subprocess.Popen[str]) -> None:
        for stream in (proc.stdout, proc.stderr):
            if stream:
                try:
                    stream.close()
                except Exception:
                    pass

    def _current_active_idp_key(self) -> tuple[str, Any]:
        chal_keys = self.idp.keys.get_challenge_public_keys()
        active_kid = self.idp.keys.active_challenge_kid
        idp_pk = public_key_from_pem(chal_keys[active_kid]["public_key_pem"].encode("ascii"))
        self.ks.pin_idp_public_key(active_kid, idp_pk)
        return active_kid, idp_pk

    def _sync_state_locked(self) -> None:
        slots = [
            {
                "env_file": s.env_path.name,
                "kind": s.kind,
                "initial_credential_id": s.initial_credential_id,
                "virtual_device_id": s.virtual_device_id,
            }
            for s in self._slots.values()
        ]
        try:
            self.idp.db.set_system_state("virtual_slots", slots)
        except Exception:
            pass

    def _next_virtual_hardware_id_locked(self) -> str:
        taken = {s.virtual_device_id for s in self._slots.values() if s.virtual_device_id}
        idx = 1
        while True:
            cand = f"VIRT-{idx:02d}"
            if cand not in taken:
                return cand
            idx += 1

    def _next_unique_credential_id_locked(self, prefix: str = "cred_esp32_virt") -> str:
        running = {s.initial_credential_id for s in self._slots.values()}
        idx = 1
        while True:
            cand = f"{prefix}_{idx:02d}"
            if cand not in running and not self.idp.db.get_credential(cand):
                return cand
            idx += 1

    @staticmethod
    def validate_device_id(raw_id: str) -> str:
        cid = raw_id.strip()
        if cid == "cred_esp32_unprovisioned" or not _VALID_DEVICE_ID_RE.fullmatch(cid):
            raise ValueError("Device ID must be 2-48 characters using letters, numbers, '.', '-', or '_'")
        return cid

    def get_slot_info(self, port: str) -> dict[str, Any] | None:
        with self._lock:
            slot = self._slots.get(port)
            if not slot:
                return None
            return {
                "port": slot.port,
                "kind": slot.kind,
                "initial_credential_id": slot.initial_credential_id,
                "virtual_device_id": slot.virtual_device_id,
                "env_file": slot.env_path.name,
            }

    def has_saved_state(self) -> bool:
        try:
            return bool(self.idp.db.has_system_state("virtual_slots"))
        except Exception:
            return False

    def _start_sim_process(self, env_path: Path, counter: int = 0) -> tuple[subprocess.Popen[str], str]:
        self._ensure_sim_binary()
        args = [str(self._sim_bin), str(env_path), "--persist"]
        if counter > 0:
            args.extend(["--counter", str(counter)])
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        pty_line = proc.stdout.readline().strip() if proc.stdout else ""
        if not pty_line.startswith("PTY_PORT="):
            sim_err = proc.stderr.read() if proc.stderr else ""
            proc.terminate()
            proc.wait(timeout=3)
            self._close_pipes(proc)
            raise RuntimeError(f"ESP32 simulator failed to start: {sim_err or pty_line}")
        return proc, pty_line.replace("PTY_PORT=", "")

    def _refresh_env_idp_key(self, env_path: Path) -> str:
        """Keep existing credential/helper/pairing intact while pinning current active IDP key if paired."""
        lines = env_path.read_text(encoding="utf-8").splitlines()
        kv: dict[str, str] = {}
        for raw in lines:
            if "=" in raw:
                k, v = raw.split("=", 1)
                kv[k] = v
        cred_id = kv.get("credential_id", "cred_esp32_unprovisioned")
        if "idp_kid" in kv or "host_key_id" in kv:
            active_kid, idp_pk = self._current_active_idp_key()
            idp_hex = public_key_to_raw(idp_pk).hex()
            updated: list[str] = []
            saw_kid = False
            saw_pub = False
            for raw in lines:
                if raw.startswith("idp_kid="):
                    updated.append(f"idp_kid={active_kid}")
                    saw_kid = True
                elif raw.startswith("idp_pub_hex="):
                    updated.append(f"idp_pub_hex={idp_hex}")
                    saw_pub = True
                else:
                    updated.append(raw)
            if not saw_kid:
                updated.append(f"idp_kid={active_kid}")
            if not saw_pub:
                updated.append(f"idp_pub_hex={idp_hex}")
            env_path.write_text("\n".join(updated) + "\n", encoding="utf-8")
        return cred_id

    def restore_saved_slots(self) -> int:
        """Restore saved virtual ESP32 simulators and their enrolled state after Stop/Restart."""
        with self._lock:
            self._prune_dead_locked()
            saved = self.idp.db.get_system_state("virtual_slots", [])
            if not isinstance(saved, list):
                return 0
            restored = 0
            for item in saved:
                if not isinstance(item, dict):
                    continue
                env_name = str(item.get("env_file") or "")
                if not env_name:
                    continue
                env_path = (self.data_dir / env_name).resolve()
                if env_path.parent != self.data_dir.resolve() or not env_path.exists():
                    continue
                cred_id = self._refresh_env_idp_key(env_path)
                kind = str(item.get("kind") or ("enrolled" if cred_id != "cred_esp32_unprovisioned" else "blank"))
                vdev_id = str(item.get("virtual_device_id") or "") or (
                    cred_id if cred_id != "cred_esp32_unprovisioned" else self._next_virtual_hardware_id_locked()
                )
                if cred_id != "cred_esp32_unprovisioned":
                    # Restore demo/enrolled credential identity cleanly and sync counter
                    cred_row = self.idp.db.get_credential(cred_id)
                    last_ctr = int(cred_row["last_counter"]) if cred_row else 0
                else:
                    last_ctr = 0
                try:
                    proc, port = self._start_sim_process(env_path, counter=last_ctr)
                except Exception:
                    continue
                self._slots[port] = _VirtualSimSlot(
                    port=port,
                    proc=proc,
                    env_path=env_path,
                    kind=kind,
                    initial_credential_id=cred_id,
                    virtual_device_id=vdev_id,
                )
                restored += 1
            self._sync_state_locked()
            return restored

    def list_ports(self) -> list[str]:
        with self._lock:
            self._prune_dead_locked()
            return list(self._slots.keys())

    def list_devices(self) -> list[dict[str, Any]]:
        with self._lock:
            self._prune_dead_locked()
            return [
                {
                    "port": s.port,
                    "kind": s.kind,
                    "initial_credential_id": s.initial_credential_id,
                    "virtual_device_id": s.virtual_device_id,
                    "pid": s.proc.pid,
                }
                for s in self._slots.values()
            ]

    def spawn_blank(self, *, count: int = 1, device_id: str | None = None) -> dict[str, Any] | list[dict[str, Any]]:
        """Start one or more unprovisioned C ESP32 simulators ready for naming & SRAM-PUF registration."""
        if count < 1 or count > 10:
            raise ValueError("Count must be between 1 and 10")
        created: list[dict[str, Any]] = []
        with self._lock:
            self._prune_dead_locked()
            for idx in range(1, count + 1):
                if device_id and device_id.strip():
                    base = self.validate_device_id(device_id)
                    vdev_id = base if count == 1 else f"{base}_{idx:02d}"
                else:
                    vdev_id = self._next_virtual_hardware_id_locked()
                if any(s.virtual_device_id == vdev_id for s in self._slots.values()):
                    raise ValueError(f"Virtual slot ID '{vdev_id}' is already in use")
                env_path = self.data_dir / f"sim_blank_{uuid.uuid4().hex[:8]}.env"
                sram_ref = os.urandom(PUF_SRAM_BYTES)
                env_path.write_text(
                    "\n".join(
                        [
                            "credential_id=cred_esp32_unprovisioned",
                            f"sram_ref_hex={sram_ref.hex()}",
                        ]
                    ),
                    encoding="utf-8",
                )
                proc, port = self._start_sim_process(env_path)
                slot = _VirtualSimSlot(
                    port=port,
                    proc=proc,
                    env_path=env_path,
                    kind="blank",
                    initial_credential_id="cred_esp32_unprovisioned",
                    virtual_device_id=vdev_id,
                )
                self._slots[port] = slot
                created.append(
                    {
                        "port": port,
                        "kind": "blank",
                        "initial_credential_id": "cred_esp32_unprovisioned",
                        "virtual_device_id": vdev_id,
                    }
                )
            self._sync_state_locked()
            return created[0] if count == 1 and not device_id else created

    def spawn_custom(
        self,
        *,
        device_id: str | None = None,
        owner_name: str | None = None,
        device_label: str | None = None,
        count: int = 1,
        provisioned: bool = True,
    ) -> list[dict[str, Any]]:
        """Spawn one or multiple Virtual ESP32 simulators with distinct custom or auto-generated Device IDs."""
        if count < 1 or count > 10:
            raise ValueError("Count must be between 1 and 10")
        if not provisioned:
            res = self.spawn_blank(count=count, device_id=device_id)
            return res if isinstance(res, list) else [res]

        clean_base = self.validate_device_id(device_id) if (device_id and device_id.strip()) else ""
        clean_owner = owner_name.strip() if (owner_name and owner_name.strip()) else ""
        clean_label = device_label.strip() if (device_label and device_label.strip()) else ""

        created: list[dict[str, Any]] = []
        with self._lock:
            self._prune_dead_locked()
            active_kid, idp_pk = self._current_active_idp_key()
            planned_ids: list[str] = []
            running = {s.initial_credential_id for s in self._slots.values()}
            for idx in range(1, count + 1):
                if clean_base:
                    cand = clean_base if count == 1 else f"{clean_base}_{idx:02d}"
                    if len(cand) > 48:
                        cand = cand[:48]
                    if cand in running or cand in planned_ids or self.idp.db.get_credential(cand):
                        raise ValueError(f"Device ID '{cand}' already exists")
                else:
                    cand = self._next_unique_credential_id_locked("cred_esp32_virt")
                    while cand in planned_ids:
                        num = int(cand.rsplit("_", 1)[-1]) + 1
                        cand = f"cred_esp32_virt_{num:02d}"
                        while cand in running or self.idp.db.get_credential(cand):
                            num += 1
                            cand = f"cred_esp32_virt_{num:02d}"
                planned_ids.append(cand)

            for idx, cred_id in enumerate(planned_ids, start=1):
                owner = clean_owner or f"Virtual User ({cred_id})"
                dev_num = f"{clean_label} #{idx}" if (clean_label and count > 1) else (clean_label or cred_id)
                dev_label = f"{dev_num} (Virtual ESP32)"
                user = self.idp.db.create_user(owner)
                sram_ref = os.urandom(PUF_SRAM_BYTES)
                secret = os.urandom(32)
                puf_res = puf_enroll(sram_ref, cred_id.encode("utf-8"), key_version=1, secret_override=secret)
                self.idp.db.create_credential(
                    user_id=user["user_id"],
                    device_public_key_b64=b64url_encode(puf_res.device_public_key_raw),
                    device_label=dev_label,
                    credential_id=cred_id,
                )
                host_kid, host_pub = self.ks.create_host_key_for_credential(cred_id)
                self.idp.db.create_host_pairing(
                    credential_id=cred_id,
                    lae_key_id=self.lae_kid,
                    host_public_key_b64=b64url_encode(host_pub),
                    host_key_id=host_kid,
                )
                sim_env = self.data_dir / f"sim_virt_{uuid.uuid4().hex[:8]}.env"
                sim_env.write_text(
                    "\n".join(
                        [
                            f"credential_id={cred_id}",
                            f"host_key_id={host_kid}",
                            f"idp_kid={active_kid}",
                            f"sram_ref_hex={sram_ref.hex()}",
                            f"secret_hex={secret.hex()}",
                            f"host_pub_hex={host_pub.hex()}",
                            f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}",
                        ]
                    ),
                    encoding="utf-8",
                )
                import hashlib
                puf_fp = hashlib.sha256(puf_res.device_public_key_raw).hexdigest()[:16]
                self.idp.db.upsert_device_cache(
                    owner_name=owner,
                    device_number=dev_num,
                    credential_id=cred_id,
                    puf_fingerprint=puf_fp,
                    transport="virtual",
                    chip_model="ESP32-D0WDQ6",
                    sim_env_path=sim_env.name,
                    status="active",
                )
                proc, port = self._start_sim_process(sim_env, counter=0)
                slot = _VirtualSimSlot(
                    port=port,
                    proc=proc,
                    env_path=sim_env,
                    kind="custom",
                    initial_credential_id=cred_id,
                    virtual_device_id=cred_id,
                )
                self._slots[port] = slot
                created.append(
                    {
                        "port": port,
                        "kind": "custom",
                        "initial_credential_id": cred_id,
                        "virtual_device_id": cred_id,
                        "owner_name": owner,
                        "device_label": dev_label,
                    }
                )
            self._sync_state_locked()
            return created

    def spawn_demo(self, *, reactivate_if_revoked: bool = False) -> dict[str, Any]:
        """Start the next unused pre-enrolled demo virtual C ESP32 simulator."""
        with self._lock:
            self._prune_dead_locked()
            running_creds = {s.initial_credential_id for s in self._slots.values()}
            idx = 1
            while f"cred_esp32_demo_{idx:02d}" in running_creds:
                idx += 1
            cred_id = f"cred_esp32_demo_{idx:02d}"
            sim_env = self.data_dir / ("sim_device.env" if idx == 1 else f"sim_device_{idx}.env")
            active_kid, idp_pk = self._current_active_idp_key()

            default_names = ["Alice Researcher", "Bob Researcher", "Carol Researcher", "Dave Researcher"]
            existing_cred = self.idp.db.get_credential(cred_id)
            if not existing_cred or not sim_env.exists():
                display_name = default_names[idx - 1] if idx <= len(default_names) else f"Simulated Researcher #{idx}"
                user = self.idp.db.create_user(display_name)
                sram_ref = os.urandom(PUF_SRAM_BYTES)
                secret = os.urandom(32)
                puf_res = puf_enroll(sram_ref, cred_id.encode("utf-8"), key_version=1, secret_override=secret)
                if not existing_cred:
                    self.idp.db.create_credential(
                        user_id=user["user_id"],
                        device_public_key_b64=b64url_encode(puf_res.device_public_key_raw),
                        device_label=f"Virtual C ESP32-D0WDQ6 #{idx}",
                        credential_id=cred_id,
                    )
                else:
                    with self.idp.db._lock:
                        self.idp.db._conn.execute(
                            "UPDATE credentials SET device_public_key = ? WHERE credential_id = ?",
                            (b64url_encode(puf_res.device_public_key_raw), cred_id),
                        )
                host_kid, host_pub = self.ks.create_host_key_for_credential(cred_id)
                for p in self.idp.db.list_host_pairings():
                    if p["credential_id"] == cred_id and p["lae_key_id"] == self.lae_kid and p["status"] == "active" and p["host_key_id"] != host_kid:
                        self.idp.db.set_host_pairing_status(p["host_key_id"], "revoked")
                if not self.idp.db.get_host_pairing(host_kid):
                    self.idp.db.create_host_pairing(
                        credential_id=cred_id,
                        lae_key_id=self.lae_kid,
                        host_public_key_b64=b64url_encode(host_pub),
                        host_key_id=host_kid,
                    )
                sim_env.write_text(
                    "\n".join(
                        [
                            f"credential_id={cred_id}",
                            f"host_key_id={host_kid}",
                            f"idp_kid={active_kid}",
                            f"sram_ref_hex={sram_ref.hex()}",
                            f"secret_hex={secret.hex()}",
                            f"host_pub_hex={host_pub.hex()}",
                            f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}",
                        ]
                    ),
                    encoding="utf-8",
                )
            else:
                if reactivate_if_revoked and existing_cred["status"] != "active":
                    self.idp.db.set_credential_status(cred_id, "active")
                updated_lines: list[str] = []
                for raw_line in sim_env.read_text(encoding="utf-8").splitlines():
                    if raw_line.startswith("idp_kid="):
                        updated_lines.append(f"idp_kid={active_kid}")
                    elif raw_line.startswith("idp_pub_hex="):
                        updated_lines.append(f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}")
                    else:
                        updated_lines.append(raw_line)
                sim_env.write_text("\n".join(updated_lines), encoding="utf-8")

            cred_row = self.idp.db.get_credential(cred_id)
            if existing_cred:
                u_row = self.idp.db.get_user(existing_cred["user_id"])
                lbl = str(existing_cred.get("device_label") or cred_id)
                self.idp.db.upsert_device_cache(
                    owner_name=str(u_row["display_name"] if u_row else "Demo User"),
                    device_number=lbl.split(" (", 1)[0] if " (" in lbl else lbl,
                    credential_id=cred_id,
                    transport="virtual",
                    chip_model="ESP32-D0WDQ6",
                    sim_env_path=sim_env.name,
                    status=str(existing_cred.get("status") or "active"),
                )
            elif cred_row:
                u_row = self.idp.db.get_user(cred_row["user_id"])
                self.idp.db.upsert_device_cache(
                    owner_name=str(u_row["display_name"] if u_row else "Demo User"),
                    device_number=str(cred_row.get("device_label") or cred_id),
                    credential_id=cred_id,
                    puf_fingerprint="",
                    transport="virtual",
                    chip_model="ESP32-D0WDQ6",
                    sim_env_path=sim_env.name,
                    status=str(cred_row.get("status") or "active"),
                )
            last_counter = int(cred_row["last_counter"]) if cred_row else 0
            proc, port = self._start_sim_process(sim_env, counter=last_counter)
            slot = _VirtualSimSlot(
                port=port,
                proc=proc,
                env_path=sim_env,
                kind="demo",
                initial_credential_id=cred_id,
                virtual_device_id=cred_id,
            )
            self._slots[port] = slot
            self._sync_state_locked()
            return {"port": port, "kind": "demo", "initial_credential_id": cred_id, "virtual_device_id": cred_id}

    def update_slot_after_enroll(self, port: str, credential_id: str) -> str:
        with self._lock:
            slot = self._slots.get(port)
            if not slot:
                return ""
            slot.initial_credential_id = credential_id
            slot.virtual_device_id = credential_id
            if slot.kind == "blank":
                slot.kind = "enrolled"
            self._sync_state_locked()
            return slot.env_path.name

    def remove_port(self, port: str, *, delete_env: bool = True, save_state: bool = True) -> bool:
        with self._lock:
            slot = self._slots.pop(port, None)
        if not slot:
            return False
        try:
            slot.proc.terminate()
            slot.proc.wait(timeout=3)
        except Exception:
            slot.proc.kill()
        finally:
            self._close_pipes(slot.proc)
            if delete_env and slot.kind in ("blank", "enrolled", "custom") and slot.env_path.exists():
                try:
                    slot.env_path.unlink()
                except OSError:
                    pass
        if save_state:
            with self._lock:
                self._sync_state_locked()
        return True

    def remove_by_credential(self, credential_id: str, *, delete_env: bool = True) -> int:
        with self._lock:
            ports = [p for p, s in self._slots.items() if s.initial_credential_id == credential_id]
        removed = 0
        for p in ports:
            if self.remove_port(p, delete_env=delete_env, save_state=True):
                removed += 1
        return removed

    def clear_all(self, *, preserve_state: bool = False) -> int:
        with self._lock:
            ports = list(self._slots.keys())
        removed = 0
        for p in ports:
            if self.remove_port(p, delete_env=not preserve_state, save_state=not preserve_state):
                removed += 1
        if not preserve_state:
            with self._lock:
                self._sync_state_locked()
        return removed
