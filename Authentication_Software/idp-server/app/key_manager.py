"""IDP cryptographic key manager (challenge & OIDC JWT signing keys, rotation, revocation & auto-rotation)."""

from __future__ import annotations

import hashlib
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable

from cryptography.hazmat.primitives.asymmetric import ec

from btp3_proto.signatures import (
    b64url_encode,
    generate_p256_keypair,
    private_key_from_pem,
    private_key_to_pem,
    public_key_to_jwk,
    public_key_to_pem,
    public_key_to_raw,
    sign_jwt_es256,
    sign_p256_raw,
)
from database.db import IDPDatabase


def _thumbprint_from_raw(raw_pub: bytes) -> str:
    return hashlib.sha256(raw_pub).hexdigest()[:16]


def _next_version_kid(prefix: str, existing_kids: set[str]) -> str:
    max_num = 0
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    for k in existing_kids:
        m = pattern.match(k)
        if m:
            max_num = max(max_num, int(m.group(1)))
    candidate = f"{prefix}{max_num + 1}"
    while candidate in existing_kids:
        max_num += 1
        candidate = f"{prefix}{max_num + 1}"
    return candidate


class IDPKeyManager:
    """Manages IDP challenge-signing and OIDC JWT signing keys with kid-based rotation."""

    def __init__(self, keys_dir: str | Path, db: IDPDatabase):
        self.keys_dir = Path(keys_dir)
        self.keys_dir.mkdir(parents=True, exist_ok=True)
        self.db = db
        self._lock = threading.RLock()
        self._challenge_keys: dict[str, ec.EllipticCurvePrivateKey] = {}
        self._all_challenge_kids: set[str] = set()
        self._active_challenge_kid: str = ""
        self._oidc_keys: dict[str, ec.EllipticCurvePrivateKey] = {}
        self._all_oidc_kids: set[str] = set()
        self._active_oidc_kid: str = ""

        self._auto_interval_s: int = 0
        self._auto_include_oidc: bool = False
        self._auto_sync_connected: bool = True
        self._last_rotated_at: int | None = None
        self._next_rotation_at: int | None = None
        self._last_sync: dict[str, Any] | None = None
        self._on_auto_rotate: Callable[[str, str, bool], Any] | None = None
        self._sched_stop = threading.Event()
        self._sched_wake = threading.Event()
        self._sched_thread: threading.Thread | None = None

        self._load_or_init_keys()
        self._load_rotation_config()

    def _load_or_init_keys(self) -> None:
        existing_db_chal = {
            row["kid"]: row["status"] for row in self.db.list_idp_signing_keys("challenge_sig")
        }
        chal_files = [
            p for p in sorted(self.keys_dir.glob("idp_challenge_*.pem")) if not p.name.endswith(".pub.pem")
        ]
        if not chal_files:
            self.rotate_challenge_key(kid="idp-sig-v1")
        else:
            for p in chal_files:
                kid = p.stem.replace("idp_challenge_", "")
                self._all_challenge_kids.add(kid)
                if existing_db_chal.get(kid) == "revoked":
                    continue
                sk = private_key_from_pem(p.read_bytes())
                self._challenge_keys[kid] = sk
                pem = public_key_to_pem(sk.public_key()).decode("ascii")
                if kid not in existing_db_chal:
                    self.db.register_idp_signing_key(kid, "challenge_sig", pem, status="overlap")
                elif existing_db_chal.get(kid) not in ("active", "overlap"):
                    self.db.set_idp_signing_key_status(kid, "overlap")

            if not self._challenge_keys:
                self.rotate_challenge_key()
            else:
                active_from_db = [k for k in self._challenge_keys if existing_db_chal.get(k) == "active"]
                self._active_challenge_kid = (
                    active_from_db[0] if active_from_db else sorted(self._challenge_keys.keys())[-1]
                )
                for k in self._challenge_keys:
                    st = "active" if k == self._active_challenge_kid else "overlap"
                    if existing_db_chal.get(k) != st:
                        self.db.set_idp_signing_key_status(k, st)

        existing_db_oidc = {
            row["kid"]: row["status"] for row in self.db.list_idp_signing_keys("oidc_jwt")
        }
        oidc_files = [
            p for p in sorted(self.keys_dir.glob("idp_oidc_*.pem")) if not p.name.endswith(".pub.pem")
        ]
        if not oidc_files:
            self.rotate_oidc_key(kid="idp-oidc-v1")
        else:
            for p in oidc_files:
                kid = p.stem.replace("idp_oidc_", "")
                self._all_oidc_kids.add(kid)
                if existing_db_oidc.get(kid) == "revoked":
                    continue
                sk = private_key_from_pem(p.read_bytes())
                self._oidc_keys[kid] = sk
                pem = public_key_to_pem(sk.public_key()).decode("ascii")
                if kid not in existing_db_oidc:
                    self.db.register_idp_signing_key(kid, "oidc_jwt", pem, status="overlap")
                elif existing_db_oidc.get(kid) not in ("active", "overlap"):
                    self.db.set_idp_signing_key_status(kid, "overlap")

            if not self._oidc_keys:
                self.rotate_oidc_key()
            else:
                active_from_db = [k for k in self._oidc_keys if existing_db_oidc.get(k) == "active"]
                self._active_oidc_kid = (
                    active_from_db[0] if active_from_db else sorted(self._oidc_keys.keys())[-1]
                )
                for k in self._oidc_keys:
                    st = "active" if k == self._active_oidc_kid else "overlap"
                    if existing_db_oidc.get(k) != st:
                        self.db.set_idp_signing_key_status(k, st)

    def _load_rotation_config(self) -> None:
        saved = self.db.get_system_state("key_rotation_config", {})
        if isinstance(saved, dict):
            self._auto_interval_s = max(0, int(saved.get("interval_seconds") or 0))
            self._auto_include_oidc = bool(saved.get("include_oidc", False))
            self._auto_sync_connected = bool(saved.get("sync_connected", True))
            lr = saved.get("last_rotated_at")
            self._last_rotated_at = int(lr) if isinstance(lr, int) else None
            if self._auto_interval_s > 0:
                self._next_rotation_at = int(time.time()) + self._auto_interval_s
                self._ensure_scheduler_running()

    def _save_rotation_config(self) -> None:
        self.db.set_system_state(
            "key_rotation_config",
            {
                "interval_seconds": self._auto_interval_s,
                "include_oidc": self._auto_include_oidc,
                "sync_connected": self._auto_sync_connected,
                "last_rotated_at": self._last_rotated_at,
                "next_rotation_at": self._next_rotation_at,
            },
        )

    def set_auto_rotate_callback(self, callback: Callable[[str, str, bool], Any] | None) -> None:
        self._on_auto_rotate = callback

    def record_sync_result(self, result: dict[str, Any]) -> None:
        with self._lock:
            self._last_sync = {
                "at": int(time.time()),
                "kid": self._active_challenge_kid,
                **result,
            }

    def _ensure_scheduler_running(self) -> None:
        if self._sched_thread and self._sched_thread.is_alive():
            return
        self._sched_stop.clear()
        self._sched_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._sched_thread.start()

    def stop_scheduler(self) -> None:
        self._sched_stop.set()
        self._sched_wake.set()
        if self._sched_thread and self._sched_thread.is_alive():
            self._sched_thread.join(timeout=1.5)

    def _scheduler_loop(self) -> None:
        while not self._sched_stop.is_set():
            with self._lock:
                interval = self._auto_interval_s
                next_at = self._next_rotation_at
                include_oidc = self._auto_include_oidc
                sync_connected = self._auto_sync_connected
            if interval <= 0 or next_at is None:
                self._sched_wake.wait(timeout=1.0)
                self._sched_wake.clear()
                continue
            wait_s = max(0.0, float(next_at) - time.time())
            if wait_s > 0:
                woken = self._sched_wake.wait(timeout=min(wait_s, 1.0))
                if woken:
                    self._sched_wake.clear()
                continue
            try:
                new_kid = self.rotate_challenge_key(audit_action="IDP_CHALLENGE_KEY_AUTO_ROTATED")
                if include_oidc:
                    self.rotate_oidc_key(audit_action="IDP_OIDC_KEY_AUTO_ROTATED")
                raw_pub_b64 = ""
                with self._lock:
                    sk = self._challenge_keys.get(new_kid)
                    if sk:
                        raw_pub_b64 = b64url_encode(public_key_to_raw(sk.public_key()))
                    self._next_rotation_at = int(time.time()) + self._auto_interval_s
                    self._save_rotation_config()
                if self._on_auto_rotate and raw_pub_b64:
                    sync_res = self._on_auto_rotate(new_kid, raw_pub_b64, sync_connected)
                    if isinstance(sync_res, dict):
                        self.record_sync_result(sync_res)
            except Exception:
                with self._lock:
                    if self._auto_interval_s > 0:
                        self._next_rotation_at = int(time.time()) + self._auto_interval_s

    def configure_auto_rotation(
        self,
        interval_seconds: int,
        *,
        include_oidc: bool = False,
        sync_connected: bool = True,
    ) -> dict[str, Any]:
        interval = max(0, min(int(interval_seconds), 86400))
        if 0 < interval < 10:
            raise ValueError("Auto-rotation interval must be 0 (off) or at least 10 seconds")
        with self._lock:
            self._auto_interval_s = interval
            self._auto_include_oidc = bool(include_oidc)
            self._auto_sync_connected = bool(sync_connected)
            self._next_rotation_at = (int(time.time()) + interval) if interval > 0 else None
            self._save_rotation_config()
            if interval > 0:
                self._ensure_scheduler_running()
            self._sched_wake.set()
        self.db.log_audit(
            "IDP_AUTO_ROTATION_CONFIGURED",
            "admin",
            "success",
            details={
                "interval_seconds": interval,
                "include_oidc": bool(include_oidc),
                "sync_connected": bool(sync_connected),
            },
        )
        return self.get_key_vault_summary()["auto_rotate"]

    def rotate_challenge_key(
        self, kid: str | None = None, *, audit_action: str = "IDP_CHALLENGE_KEY_ROTATED"
    ) -> str:
        with self._lock:
            db_kids = {r["kid"] for r in self.db.list_idp_signing_keys("challenge_sig")}
            all_kids = self._all_challenge_kids | db_kids
            if not kid:
                kid = _next_version_kid("idp-sig-v", all_kids)
            if not isinstance(kid, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", kid):
                raise ValueError("Invalid key ID format")
            if self._active_challenge_kid and self._active_challenge_kid in self._challenge_keys:
                prev_kid = self._active_challenge_kid
                self.db.set_idp_signing_key_status(prev_kid, "overlap")
            sk, pk = generate_p256_keypair()
            key_path = self.keys_dir / f"idp_challenge_{kid}.pem"
            key_path.write_bytes(private_key_to_pem(sk))
            os.chmod(key_path, 0o600)
            pub_path = self.keys_dir / f"idp_challenge_{kid}.pub.pem"
            pub_path.write_bytes(public_key_to_pem(pk))
            self._challenge_keys[kid] = sk
            self._all_challenge_kids.add(kid)
            self._active_challenge_kid = kid
            self.db.register_idp_signing_key(kid, "challenge_sig", public_key_to_pem(pk).decode("ascii"), status="active")
            now = int(time.time())
            self._last_rotated_at = now
            if self._auto_interval_s > 0:
                self._next_rotation_at = now + self._auto_interval_s
            self._save_rotation_config()
            self.db.log_audit(audit_action, "admin", "success", target_id=kid)
            return kid

    def rotate_oidc_key(
        self, kid: str | None = None, *, audit_action: str = "IDP_OIDC_KEY_ROTATED"
    ) -> str:
        with self._lock:
            db_kids = {r["kid"] for r in self.db.list_idp_signing_keys("oidc_jwt")}
            all_kids = self._all_oidc_kids | db_kids
            if not kid:
                kid = _next_version_kid("idp-oidc-v", all_kids)
            if not isinstance(kid, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", kid):
                raise ValueError("Invalid OIDC key ID format")
            if self._active_oidc_kid and self._active_oidc_kid in self._oidc_keys:
                self.db.set_idp_signing_key_status(self._active_oidc_kid, "overlap")
            sk, pk = generate_p256_keypair()
            key_path = self.keys_dir / f"idp_oidc_{kid}.pem"
            key_path.write_bytes(private_key_to_pem(sk))
            os.chmod(key_path, 0o600)
            self._oidc_keys[kid] = sk
            self._all_oidc_kids.add(kid)
            self._active_oidc_kid = kid
            self.db.register_idp_signing_key(kid, "oidc_jwt", public_key_to_pem(pk).decode("ascii"), status="active")
            now = int(time.time())
            self._last_rotated_at = now
            self._save_rotation_config()
            self.db.log_audit(audit_action, "admin", "success", target_id=kid)
            return kid

    def revoke_key(self, kid: str, purpose: str = "challenge_sig") -> dict[str, Any]:
        with self._lock:
            if purpose == "challenge_sig":
                if kid == self._active_challenge_kid:
                    raise ValueError("Cannot revoke the active challenge signing key; rotate to a new key first")
                if kid not in self._challenge_keys and not any(
                    r["kid"] == kid for r in self.db.list_idp_signing_keys("challenge_sig")
                ):
                    raise KeyError(f"Unknown challenge signing key: {kid}")
                self._challenge_keys.pop(kid, None)
                self.db.set_idp_signing_key_status(kid, "revoked")
            elif purpose == "oidc_jwt":
                if kid == self._active_oidc_kid:
                    raise ValueError("Cannot revoke the active OIDC signing key; rotate to a new key first")
                if kid not in self._oidc_keys and not any(
                    r["kid"] == kid for r in self.db.list_idp_signing_keys("oidc_jwt")
                ):
                    raise KeyError(f"Unknown OIDC signing key: {kid}")
                self._oidc_keys.pop(kid, None)
                self.db.set_idp_signing_key_status(kid, "revoked")
            else:
                raise ValueError("purpose must be challenge_sig or oidc_jwt")
            self.db.log_audit("IDP_KEY_REVOKED", "admin", "success", target_id=kid, details={"purpose": purpose})
            return {"kid": kid, "purpose": purpose, "status": "revoked"}

    @property
    def active_challenge_kid(self) -> str:
        with self._lock:
            return self._active_challenge_kid

    @property
    def active_oidc_kid(self) -> str:
        with self._lock:
            return self._active_oidc_kid

    def active_challenge_public_raw_b64(self) -> str:
        with self._lock:
            sk = self._challenge_keys[self._active_challenge_kid]
            return b64url_encode(public_key_to_raw(sk.public_key()))

    def sign_challenge(self, challenge_bytes: bytes) -> tuple[bytes, str]:
        with self._lock:
            kid = self._active_challenge_kid
            sk = self._challenge_keys[kid]
        return sign_p256_raw(sk, challenge_bytes), kid

    def get_challenge_public_keys(self) -> dict[str, dict[str, str]]:
        """Return non-revoked pinned public keys (PEM + hex raw 65B + thumbprint) for ESP32/LA distribution."""
        with self._lock:
            out: dict[str, dict[str, str]] = {}
            for kid, sk in self._challenge_keys.items():
                pk = sk.public_key()
                raw_pk = public_key_to_raw(pk)
                out[kid] = {
                    "kid": kid,
                    "status": "active" if kid == self._active_challenge_kid else "overlap",
                    "thumbprint": _thumbprint_from_raw(raw_pk),
                    "public_key_pem": public_key_to_pem(pk).decode("ascii"),
                    "public_key_raw_hex": raw_pk.hex(),
                }
            return out

    def get_key_vault_summary(self) -> dict[str, Any]:
        """Return complete key ring metadata for Challenge and OIDC signing keys plus auto-rotation state."""
        with self._lock:
            chal_db_rows = self.db.list_idp_signing_keys("challenge_sig")
            oidc_db_rows = self.db.list_idp_signing_keys("oidc_jwt")

            def _build_rows(rows: list[dict[str, Any]], live_map: dict[str, ec.EllipticCurvePrivateKey], active_kid: str) -> list[dict[str, Any]]:
                items: list[dict[str, Any]] = []
                for r in rows:
                    kid = r["kid"]
                    status = str(r["status"])
                    if kid == active_kid:
                        status = "active"
                    elif status != "revoked" and kid in live_map:
                        status = "overlap"
                    thumb = ""
                    raw_hex = ""
                    sk = live_map.get(kid)
                    if sk is not None:
                        raw_pk = public_key_to_raw(sk.public_key())
                        thumb = _thumbprint_from_raw(raw_pk)
                        raw_hex = raw_pk.hex()
                    else:
                        thumb = hashlib.sha256(str(r.get("public_key_pem") or "").encode("ascii")).hexdigest()[:16]
                    items.append(
                        {
                            "kid": kid,
                            "purpose": str(r["purpose"]),
                            "status": status,
                            "thumbprint": thumb,
                            "created_at": int(r.get("created_at") or 0),
                            "public_key_raw_hex": raw_hex,
                        }
                    )
                items.sort(key=lambda x: (0 if x["status"] == "active" else (1 if x["status"] == "overlap" else 2), -x["created_at"], x["kid"]))
                return items

            now = int(time.time())
            seconds_remaining = None
            if self._auto_interval_s > 0 and self._next_rotation_at is not None:
                seconds_remaining = max(0, int(self._next_rotation_at) - now)

            return {
                "active_kid": self._active_challenge_kid,
                "active_oidc_kid": self._active_oidc_kid,
                "keys": self.get_challenge_public_keys(),
                "challenge_keys": _build_rows(chal_db_rows, self._challenge_keys, self._active_challenge_kid),
                "oidc_keys": _build_rows(oidc_db_rows, self._oidc_keys, self._active_oidc_kid),
                "auto_rotate": {
                    "enabled": self._auto_interval_s > 0,
                    "interval_seconds": self._auto_interval_s,
                    "include_oidc": self._auto_include_oidc,
                    "sync_connected": self._auto_sync_connected,
                    "last_rotated_at": self._last_rotated_at,
                    "next_rotation_at": self._next_rotation_at,
                    "seconds_remaining": seconds_remaining,
                    "last_sync": dict(self._last_sync) if self._last_sync else None,
                },
            }

    def sign_id_token(self, claims: dict[str, Any]) -> str:
        with self._lock:
            kid = self._active_oidc_kid
            sk = self._oidc_keys[kid]
        return sign_jwt_es256(claims, sk, kid)

    def get_jwks(self) -> dict[str, list[dict[str, str]]]:
        with self._lock:
            keys = [public_key_to_jwk(sk.public_key(), kid) for kid, sk in self._oidc_keys.items()]
            return {"keys": keys}
