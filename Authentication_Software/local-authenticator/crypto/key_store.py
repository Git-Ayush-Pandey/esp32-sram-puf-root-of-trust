"""Key storage for Local Authenticator: LAE X25519 key, per-device Host P-256 keys, and pinned IDP keys."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec

from btp3_proto.hpke import generate_x25519_keypair
from btp3_proto.signatures import (
    b64url_decode,
    b64url_encode,
    generate_p256_keypair,
    private_key_from_pem,
    private_key_to_pem,
    public_key_from_pem,
    public_key_to_pem,
    public_key_to_raw,
)


class KeyStore:
    """Manages LAE private key, per-device host pairing signing keys, and pinned IDP public keys."""

    def __init__(self, keystore_path: str | Path, *, use_os_keychain: bool = False):
        self.path = Path(keystore_path)
        self.use_os_keychain = use_os_keychain and sys.platform == "darwin"
        self.security_tier = "macos_keychain" if self.use_os_keychain else "dev_file_0600"
        self._data: dict[str, Any] = {
            "lae": None,
            "host_keys": {},
            "idp_public_keys": {},
        }
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            self._data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
        tmp_path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
        os.replace(tmp_path, self.path)

    def _store_secret_in_keychain(self, account: str, secret_text: str) -> bool:
        if not self.use_os_keychain:
            return False
        try:
            subprocess.run(
                [
                    "security",
                    "add-generic-password",
                    "-U",
                    "-a",
                    account,
                    "-s",
                    "org.btp3.local-authenticator",
                    "-w",
                    secret_text,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            return True
        except Exception:
            return False

    def _load_secret_from_keychain(self, account: str) -> str | None:
        if not self.use_os_keychain:
            return None
        try:
            res = subprocess.run(
                [
                    "security",
                    "find-generic-password",
                    "-a",
                    account,
                    "-s",
                    "org.btp3.local-authenticator",
                    "-w",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            return res.stdout.strip()
        except Exception:
            return None

    def ensure_lae_keypair(self, lae_key_id: str | None = None) -> tuple[str, bytes]:
        """Return (lae_key_id, lae_public_key_raw_32B), creating one if needed."""
        if self._data.get("lae"):
            rec = self._data["lae"]
            return rec["lae_key_id"], b64url_decode(rec["public_key_b64"])
        sk_bytes, pk_bytes = generate_x25519_keypair()
        kid = lae_key_id or f"lae_{uuid.uuid4().hex[:16]}"
        sk_b64 = b64url_encode(sk_bytes)
        in_kc = self._store_secret_in_keychain(f"lae:{kid}", sk_b64)
        self._data["lae"] = {
            "lae_key_id": kid,
            "public_key_b64": b64url_encode(pk_bytes),
            "private_key_b64": None if in_kc else sk_b64,
            "storage": "macos_keychain" if in_kc else "dev_file_0600",
        }
        self._save()
        return kid, pk_bytes

    def get_lae_key_id(self) -> str | None:
        lae = self._data.get("lae")
        return lae["lae_key_id"] if lae else None

    def get_lae_private_key(self) -> bytes:
        lae = self._data.get("lae")
        if not lae:
            raise KeyError("LAE key not provisioned")
        if lae.get("storage") == "macos_keychain":
            val = self._load_secret_from_keychain(f"lae:{lae['lae_key_id']}")
            if val:
                return b64url_decode(val)
        if not lae.get("private_key_b64"):
            raise KeyError("LAE private key unavailable")
        return b64url_decode(lae["private_key_b64"])

    def create_host_key_for_credential(
        self, credential_id: str, host_key_id: str | None = None
    ) -> tuple[str, bytes]:
        """Create and store a dedicated ECDSA P-256 host pairing key for one ESP32 credential."""
        sk, pk = generate_p256_keypair()
        hkid = host_key_id or f"host_{uuid.uuid4().hex[:16]}"
        pem_str = private_key_to_pem(sk).decode("ascii")
        pk_raw = public_key_to_raw(pk)
        in_kc = self._store_secret_in_keychain(f"host:{hkid}", pem_str)
        self._data["host_keys"][credential_id] = {
            "host_key_id": hkid,
            "public_key_b64": b64url_encode(pk_raw),
            "private_key_pem": None if in_kc else pem_str,
            "storage": "macos_keychain" if in_kc else "dev_file_0600",
        }
        self._save()
        return hkid, pk_raw

    def get_host_key_record(self, credential_id: str) -> dict[str, Any] | None:
        return self._data.get("host_keys", {}).get(credential_id)

    def get_host_private_key(self, credential_id: str) -> tuple[str, ec.EllipticCurvePrivateKey]:
        rec = self.get_host_key_record(credential_id)
        if not rec:
            raise KeyError(f"No host pairing key for credential {credential_id}")
        pem = rec.get("private_key_pem")
        if rec.get("storage") == "macos_keychain":
            kc_val = self._load_secret_from_keychain(f"host:{rec['host_key_id']}")
            if kc_val:
                pem = kc_val
        if not pem:
            raise KeyError(f"Host private key missing for {credential_id}")
        return rec["host_key_id"], private_key_from_pem(pem.encode("ascii"))

    def pin_idp_public_key(self, kid: str, pk: ec.EllipticCurvePublicKey) -> None:
        self._data["idp_public_keys"][kid] = public_key_to_pem(pk).decode("ascii")
        self._save()

    def get_idp_public_key(self, kid: str) -> ec.EllipticCurvePublicKey:
        pem = self._data.get("idp_public_keys", {}).get(kid)
        if not pem:
            raise KeyError(f"Unknown pinned IDP key id: {kid}")
        return public_key_from_pem(pem.encode("ascii"))
