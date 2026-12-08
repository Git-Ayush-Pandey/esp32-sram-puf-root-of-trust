"""SQLite database repository with thread-safe locking and secret-free audit logging."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from btp3_proto.trace import format_ns_iso as _shared_format_ns_iso

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

FORBIDDEN_AUDIT_KEYS = {
    "raw_sram",
    "sram",
    "helper_data",
    "private_key",
    "sk",
    "secret",
    "bearer_token",
    "access_token",
    "plaintext_challenge",
}

FORBIDDEN_PROTOCOL_LOG_KEYS = {
    "raw_sram",
    "sram",
    "sram_bytes",
    "helper_data",
    "private_key",
    "private_key_pem",
    "sk",
    "sk_host",
    "sk_lae",
    "sk_idp",
    "device_scalar",
    "secret",
    "bearer_token",
    "access_token",
    "plaintext_challenge",
}


def _format_ns_iso(ns: int) -> str:
    _, iso = _shared_format_ns_iso(ns)
    return iso


def _sanitize_protocol_value(val: Any, *, key_hint: str = "") -> Any:
    k_low = key_hint.lower()
    if k_low in FORBIDDEN_PROTOCOL_LOG_KEYS or "private" in k_low or "secret" in k_low or "helper_data" in k_low:
        return "[REDACTED]"
    if isinstance(val, dict):
        return {str(k): _sanitize_protocol_value(v, key_hint=str(k)) for k, v in val.items()}
    if isinstance(val, list):
        return [_sanitize_protocol_value(item) for item in val]
    if isinstance(val, (bytes, bytearray)):
        return bytes(val).hex()
    return val


def _sanitize_protocol_payload(payload: dict[str, Any] | None) -> str:
    if not payload:
        return "{}"
    clean = _sanitize_protocol_value(payload)
    return json.dumps(clean, separators=(",", ":"), sort_keys=True)


def _sanitize_audit_details(details: dict[str, Any] | None) -> str:
    if not details:
        return "{}"
    clean: dict[str, Any] = {}
    for k, v in details.items():
        if k.lower() in FORBIDDEN_AUDIT_KEYS or "private" in k.lower() or "secret" in k.lower():
            clean[k] = "[REDACTED]"
        else:
            clean[k] = v
    return json.dumps(clean, separators=(",", ":"), sort_keys=True)


class IDPDatabase:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
            self.snapshot_path: Path | None = Path(self.db_path).resolve().parent / "system_state.json"
        else:
            self.snapshot_path = None
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.executescript(schema_sql)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _row_to_dict(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return dict(row)

    def log_audit(
        self,
        event_type: str,
        actor_type: str,
        outcome: str,
        *,
        actor_id: str | None = None,
        target_id: str | None = None,
        details: dict[str, Any] | None = None,
        now: int | None = None,
    ) -> str:
        event_id = str(uuid.uuid4())
        ts = now if now is not None else int(time.time())
        details_json = _sanitize_audit_details(details)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO audit_events (event_id, event_type, actor_type, actor_id, target_id, outcome, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (event_id, event_type, actor_type, actor_id, target_id, outcome, details_json, ts),
            )
        return event_id

    def list_audit_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM audit_events ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Users ---
    def create_user(self, display_name: str, email: str | None = None, user_id: str | None = None) -> dict[str, Any]:
        uid = user_id or str(uuid.uuid4())
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                "INSERT INTO users (user_id, display_name, email, status, created_at) VALUES (?, ?, ?, 'active', ?)",
                (uid, display_name, email, now),
            )
        self.log_audit("USER_CREATED", "admin", "success", target_id=uid, details={"display_name": display_name})
        return self.get_user(uid)  # type: ignore[return-value]

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return self._row_to_dict(row)

    def list_users(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def set_user_status(self, user_id: str, status: str) -> bool:
        with self._lock:
            cur = self._conn.execute("UPDATE users SET status = ? WHERE user_id = ?", (status, user_id))
            changed = cur.rowcount > 0
        if changed:
            self.log_audit("USER_STATUS_CHANGED", "admin", "success", target_id=user_id, details={"status": status})
        return changed

    # --- Credentials (ESP32 PUF devices) ---
    def create_credential(
        self,
        *,
        user_id: str,
        device_public_key_b64: str,
        device_label: str,
        firmware_version: str = "0.1.0",
        signature_algorithm: str = "ECDSA-P256-SHA256",
        credential_id: str | None = None,
    ) -> dict[str, Any]:
        cid = credential_id or f"cred_{uuid.uuid4().hex[:24]}"
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO credentials (
                    credential_id, user_id, device_public_key, signature_algorithm,
                    device_label, firmware_version, status, last_counter, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'active', 0, ?)
                """,
                (cid, user_id, device_public_key_b64, signature_algorithm, device_label, firmware_version, now),
            )
        self.log_audit("CREDENTIAL_ENROLLED", "enrollment", "success", actor_id=user_id, target_id=cid, details={"device_label": device_label})
        return self.get_credential(cid)  # type: ignore[return-value]

    def get_credential(self, credential_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM credentials WHERE credential_id = ?", (credential_id,)).fetchone()
        return self._row_to_dict(row)

    def list_credentials(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT c.*, u.display_name, u.status AS user_status
                FROM credentials c
                JOIN users u ON u.user_id = c.user_id
                ORDER BY c.created_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def set_credential_status(self, credential_id: str, status: str) -> bool:
        now = int(time.time())
        with self._lock:
            cur = self._conn.execute("UPDATE credentials SET status = ? WHERE credential_id = ?", (status, credential_id))
            changed = cur.rowcount > 0
            if changed:
                self._conn.execute(
                    "UPDATE device_cache SET status = ?, updated_at = ? WHERE credential_id = ?",
                    (status, now, credential_id),
                )
            if changed and status == "revoked":
                # Cancel any pending auth transactions for revoked credential
                self._conn.execute(
                    "UPDATE auth_transactions SET status = 'failed', failure_reason = 'credential_revoked' WHERE credential_id = ? AND status = 'pending'",
                    (credential_id,),
                )
            if changed:
                self.write_state_snapshot()
        if changed:
            self.log_audit("CREDENTIAL_STATUS_CHANGED", "admin", "success", target_id=credential_id, details={"status": status})
        return changed

    def update_credential_counter(self, credential_id: str, new_counter: int) -> None:
        with self._lock:
            self._conn.execute("UPDATE credentials SET last_counter = ? WHERE credential_id = ?", (new_counter, credential_id))

    # --- Authenticator instances (LAE HPKE keys) ---
    def register_authenticator_instance(
        self,
        *,
        lae_public_key_b64: str,
        label: str = "Local Authenticator",
        lae_key_id: str | None = None,
    ) -> dict[str, Any]:
        kid = lae_key_id or f"lae_{uuid.uuid4().hex[:16]}"
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO authenticator_instances (lae_key_id, lae_public_key, label, key_status, created_at)
                VALUES (?, ?, ?, 'active', ?)
                """,
                (kid, lae_public_key_b64, label, now),
            )
        self.log_audit("LAE_KEY_REGISTERED", "enrollment", "success", target_id=kid, details={"label": label})
        return self.get_authenticator_instance(kid)  # type: ignore[return-value]

    def get_authenticator_instance(self, lae_key_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM authenticator_instances WHERE lae_key_id = ?", (lae_key_id,)
            ).fetchone()
        return self._row_to_dict(row)

    def list_authenticator_instances(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM authenticator_instances ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def set_lae_key_status(self, lae_key_id: str, key_status: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE authenticator_instances SET key_status = ? WHERE lae_key_id = ?",
                (key_status, lae_key_id),
            )
            changed = cur.rowcount > 0
            if changed and key_status == "revoked":
                self._conn.execute(
                    "UPDATE auth_transactions SET status = 'failed', failure_reason = 'lae_revoked' WHERE lae_key_id = ? AND status = 'pending'",
                    (lae_key_id,),
                )
        if changed:
            self.log_audit("LAE_KEY_STATUS_CHANGED", "admin", "success", target_id=lae_key_id, details={"key_status": key_status})
        return changed

    # --- Host Pairings ---
    def create_host_pairing(
        self,
        *,
        credential_id: str,
        lae_key_id: str,
        host_public_key_b64: str,
        host_key_id: str | None = None,
    ) -> dict[str, Any]:
        hkid = host_key_id or f"host_{uuid.uuid4().hex[:16]}"
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO host_pairings (host_key_id, credential_id, lae_key_id, host_public_key, status, paired_at)
                VALUES (?, ?, ?, ?, 'active', ?)
                """,
                (hkid, credential_id, lae_key_id, host_public_key_b64, now),
            )
        self.log_audit(
            "HOST_PAIRING_CREATED",
            "enrollment",
            "success",
            target_id=hkid,
            details={"credential_id": credential_id, "lae_key_id": lae_key_id},
        )
        return self.get_host_pairing(hkid)  # type: ignore[return-value]

    def get_host_pairing(self, host_key_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM host_pairings WHERE host_key_id = ?", (host_key_id,)).fetchone()
        return self._row_to_dict(row)

    def list_host_pairings(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT hp.*, a.label AS lae_label, a.key_status AS lae_status, c.device_label
                FROM host_pairings hp
                JOIN authenticator_instances a ON a.lae_key_id = hp.lae_key_id
                JOIN credentials c ON c.credential_id = hp.credential_id
                ORDER BY hp.paired_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def set_host_pairing_status(self, host_key_id: str, status: str) -> bool:
        with self._lock:
            cur = self._conn.execute("UPDATE host_pairings SET status = ? WHERE host_key_id = ?", (status, host_key_id))
            changed = cur.rowcount > 0
            if changed and status == "revoked":
                self._conn.execute(
                    "UPDATE auth_transactions SET status = 'failed', failure_reason = 'host_pairing_revoked' WHERE host_key_id = ? AND status = 'pending'",
                    (host_key_id,),
                )
        if changed:
            self.log_audit("HOST_PAIRING_STATUS_CHANGED", "admin", "success", target_id=host_key_id, details={"status": status})
        return changed

    def touch_host_pairing_used(self, host_key_id: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE host_pairings SET last_used_at = ? WHERE host_key_id = ?",
                (int(time.time()), host_key_id),
            )

    # --- OIDC Clients ---
    def upsert_oidc_client(
        self,
        *,
        client_id: str,
        client_name: str,
        redirect_uris: list[str],
        allowed_scopes: str = "openid profile",
    ) -> dict[str, Any]:
        now = int(time.time())
        r_json = json.dumps(redirect_uris)
        with self._lock:
            existing = self.get_oidc_client(client_id)
            if existing:
                self._conn.execute(
                    "UPDATE oidc_clients SET client_name = ?, redirect_uris_json = ?, allowed_scopes = ?, status = 'active' WHERE client_id = ?",
                    (client_name, r_json, allowed_scopes, client_id),
                )
            else:
                self._conn.execute(
                    """
                    INSERT INTO oidc_clients (client_id, client_name, redirect_uris_json, allowed_scopes, status, created_at)
                    VALUES (?, ?, ?, ?, 'active', ?)
                    """,
                    (client_id, client_name, r_json, allowed_scopes, now),
                )
        return self.get_oidc_client(client_id)  # type: ignore[return-value]

    def get_oidc_client(self, client_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM oidc_clients WHERE client_id = ?", (client_id,)).fetchone()
        data = self._row_to_dict(row)
        if data:
            data["redirect_uris"] = json.loads(data["redirect_uris_json"])
        return data

    # --- Discovery Sessions ---
    def create_discovery_session(
        self,
        *,
        client_id: str,
        redirect_uri: str,
        oidc_state: str,
        oidc_nonce: str,
        code_challenge: str,
        code_challenge_method: str,
        scope: str,
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        dsid = f"ds_{uuid.uuid4().hex}"
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO discovery_sessions (
                    discovery_session_id, client_id, redirect_uri, oidc_state, oidc_nonce,
                    code_challenge, code_challenge_method, scope, status, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (dsid, client_id, redirect_uri, oidc_state, oidc_nonce, code_challenge, code_challenge_method, scope, now, now + ttl_seconds),
            )
        return self.get_discovery_session(dsid)  # type: ignore[return-value]

    def get_discovery_session(self, dsid: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM discovery_sessions WHERE discovery_session_id = ?", (dsid,)
            ).fetchone()
        data = self._row_to_dict(row)
        if data:
            data["choices"] = json.loads(data["choices_json"])
        return data

    def update_discovery_session(
        self,
        dsid: str,
        *,
        agent_session_id: str | None = None,
        choices: list[dict[str, Any]] | None = None,
        status: str | None = None,
        selected_transaction_id: str | None = None,
        auth_code: str | None = None,
        error_message: str | None = None,
    ) -> None:
        fields = []
        vals: list[Any] = []
        if agent_session_id is not None:
            fields.append("agent_session_id = ?")
            vals.append(agent_session_id)
        if choices is not None:
            fields.append("choices_json = ?")
            vals.append(json.dumps(choices))
        if status is not None:
            fields.append("status = ?")
            vals.append(status)
        if selected_transaction_id is not None:
            fields.append("selected_transaction_id = ?")
            vals.append(selected_transaction_id)
        if auth_code is not None:
            fields.append("auth_code = ?")
            vals.append(auth_code)
        if error_message is not None:
            fields.append("error_message = ?")
            vals.append(error_message)
        if not fields:
            return
        vals.append(dsid)
        with self._lock:
            self._conn.execute(f"UPDATE discovery_sessions SET {', '.join(fields)} WHERE discovery_session_id = ?", vals)

    def try_claim_discovery_session_for_auth(self, dsid: str, now: int) -> tuple[dict[str, Any] | None, str | None]:
        """Atomically transition a discovered discovery_session to authenticating to prevent double-select races."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._conn.execute(
                    "SELECT * FROM discovery_sessions WHERE discovery_session_id = ?", (dsid,)
                ).fetchone()
                if not row:
                    self._conn.execute("ROLLBACK")
                    return None, "Unknown discovery session"
                ds = dict(row)
                ds["choices"] = json.loads(ds["choices_json"])
                if now > ds["expires_at"]:
                    self._conn.execute(
                        "UPDATE discovery_sessions SET status = 'expired' WHERE discovery_session_id = ?",
                        (dsid,),
                    )
                    self._conn.execute("COMMIT")
                    return None, "Discovery session expired"
                if ds["status"] != "discovered":
                    self._conn.execute("ROLLBACK")
                    return None, f"Invalid discovery session state: {ds['status']}"
                self._conn.execute(
                    "UPDATE discovery_sessions SET status = 'authenticating' WHERE discovery_session_id = ?",
                    (dsid,),
                )
                self._conn.execute("COMMIT")
                return ds, None
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    # --- Auth Transactions ---
    def create_auth_transaction(
        self,
        *,
        transaction_id: str,
        client_id: str,
        credential_id: str,
        user_id: str,
        host_key_id: str,
        lae_key_id: str,
        nonce_hash: str,
        challenge_bytes_b64: str,
        idp_signing_kid: str,
        issued_at: int,
        expires_at: int,
        discovery_session_id: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO auth_transactions (
                    transaction_id, client_id, credential_id, user_id, host_key_id, lae_key_id,
                    nonce_hash, challenge_bytes_b64, idp_signing_kid, created_at, expires_at,
                    status, discovery_session_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    transaction_id,
                    client_id,
                    credential_id,
                    user_id,
                    host_key_id,
                    lae_key_id,
                    nonce_hash,
                    challenge_bytes_b64,
                    idp_signing_kid,
                    issued_at,
                    expires_at,
                    discovery_session_id,
                ),
            )
        return self.get_auth_transaction(transaction_id)  # type: ignore[return-value]

    def get_auth_transaction(self, transaction_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM auth_transactions WHERE transaction_id = ?", (transaction_id,)
            ).fetchone()
        return self._row_to_dict(row)

    def mark_transaction_status(self, transaction_id: str, status: str, failure_reason: str | None = None) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE auth_transactions SET status = ?, failure_reason = ? WHERE transaction_id = ? AND status = 'pending'",
                (status, failure_reason, transaction_id),
            )
            return cur.rowcount > 0

    def try_consume_pending_transaction(self, transaction_id: str, now: int) -> tuple[dict[str, Any] | None, str | None]:
        """Atomically fetch and lock/consume a pending non-expired transaction to prevent replay races."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._conn.execute(
                    "SELECT * FROM auth_transactions WHERE transaction_id = ?", (transaction_id,)
                ).fetchone()
                if not row:
                    self._conn.execute("ROLLBACK")
                    return None, "unknown_transaction"
                tx = dict(row)
                if tx["status"] != "pending":
                    self._conn.execute("ROLLBACK")
                    return None, f"transaction_not_pending:{tx['status']}"
                if now > tx["expires_at"]:
                    self._conn.execute(
                        "UPDATE auth_transactions SET status = 'expired', failure_reason = 'expired' WHERE transaction_id = ?",
                        (transaction_id,),
                    )
                    self._conn.execute("COMMIT")
                    return None, "transaction_expired"
                self._conn.execute(
                    "UPDATE auth_transactions SET status = 'consumed' WHERE transaction_id = ?",
                    (transaction_id,),
                )
                self._conn.execute("COMMIT")
                return tx, None
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def finalize_transaction_result(self, transaction_id: str, success: bool, failure_reason: str | None = None) -> None:
        status = "successful" if success else "failed"
        with self._lock:
            self._conn.execute(
                "UPDATE auth_transactions SET status = ?, failure_reason = ? WHERE transaction_id = ?",
                (status, failure_reason, transaction_id),
            )

    # --- Auth Codes & Tokens ---
    def create_auth_code(
        self,
        *,
        transaction_id: str,
        client_id: str,
        user_id: str,
        redirect_uri: str,
        code_challenge: str,
        code_challenge_method: str,
        nonce: str,
        scope: str,
        ttl_seconds: int = 120,
    ) -> str:
        code = f"ac_{uuid.uuid4().hex}{uuid.uuid4().hex[:16]}"
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO auth_codes (
                    code, transaction_id, client_id, user_id, redirect_uri,
                    code_challenge, code_challenge_method, nonce, scope,
                    created_at, expires_at, consumed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (code, transaction_id, client_id, user_id, redirect_uri, code_challenge, code_challenge_method, nonce, scope, now, now + ttl_seconds),
            )
        return code

    def consume_auth_code(self, code: str, now: int) -> tuple[dict[str, Any] | None, str | None]:
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._conn.execute("SELECT * FROM auth_codes WHERE code = ?", (code,)).fetchone()
                if not row:
                    self._conn.execute("ROLLBACK")
                    return None, "invalid_code"
                rec = dict(row)
                if rec["consumed"]:
                    self._conn.execute("ROLLBACK")
                    return None, "code_already_used"
                if now > rec["expires_at"]:
                    self._conn.execute("UPDATE auth_codes SET consumed = 1 WHERE code = ?", (code,))
                    self._conn.execute("COMMIT")
                    return None, "code_expired"
                self._conn.execute("UPDATE auth_codes SET consumed = 1 WHERE code = ?", (code,))
                self._conn.execute("COMMIT")
                return rec, None
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def store_access_token(self, token_hash: str, user_id: str, client_id: str, scope: str, ttl_seconds: int = 3600) -> None:
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO access_tokens (token_hash, user_id, client_id, scope, created_at, expires_at, revoked)
                VALUES (?, ?, ?, ?, ?, ?, 0)
                """,
                (token_hash, user_id, client_id, scope, now, now + ttl_seconds),
            )

    def get_access_token(self, token_hash: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM access_tokens WHERE token_hash = ?", (token_hash,)).fetchone()
        return self._row_to_dict(row)

    def revoke_access_token(self, token_hash: str) -> bool:
        with self._lock:
            cur = self._conn.execute("UPDATE access_tokens SET revoked = 1 WHERE token_hash = ?", (token_hash,))
            return cur.rowcount > 0

    # --- IDP Signing Key Registry ---
    def register_idp_signing_key(self, kid: str, purpose: str, public_key_pem: str, status: str = "active") -> None:
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO idp_signing_keys (kid, purpose, public_key_pem, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(kid) DO UPDATE SET
                    purpose = excluded.purpose,
                    public_key_pem = excluded.public_key_pem,
                    status = excluded.status
                """,
                (kid, purpose, public_key_pem, status, now),
            )

    def set_idp_signing_key_status(self, kid: str, status: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE idp_signing_keys SET status = ? WHERE kid = ?",
                (status, kid),
            )
            return cur.rowcount > 0

    def list_idp_signing_keys(self, purpose: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if purpose:
                rows = self._conn.execute(
                    "SELECT * FROM idp_signing_keys WHERE purpose = ? ORDER BY created_at DESC", (purpose,)
                ).fetchall()
            else:
                rows = self._conn.execute("SELECT * FROM idp_signing_keys ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Persistent System State & Device Cache Memory ---
    def set_system_state(self, state_key: str, value: Any) -> dict[str, Any]:
        now = int(time.time())
        raw = json.dumps(value, separators=(",", ":"), sort_keys=True)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO system_state (state_key, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(state_key) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (state_key, raw, now),
            )
            snap = self.write_state_snapshot()
        return snap

    def get_system_state(self, state_key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._conn.execute(
                "SELECT state_json FROM system_state WHERE state_key = ?", (state_key,)
            ).fetchone()
        if not row:
            return default
        try:
            return json.loads(row["state_json"])
        except Exception:
            return default

    def has_system_state(self, state_key: str) -> bool:
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM system_state WHERE state_key = ?", (state_key,)
            ).fetchone()
        return row is not None

    def upsert_device_cache(
        self,
        *,
        owner_name: str,
        device_number: str,
        credential_id: str,
        puf_fingerprint: str = "",
        transport: str = "usb",
        chip_model: str = "ESP32",
        port: str = "",
        usb_serial: str = "",
        sim_env_path: str = "",
        status: str = "active",
    ) -> dict[str, Any]:
        now = int(time.time())
        t_clean = "virtual" if transport == "virtual" else "usb"
        s_clean = status if status in ("active", "revoked", "cached") else "cached"
        with self._lock:
            existing = self._conn.execute(
                "SELECT * FROM device_cache WHERE credential_id = ?", (credential_id,)
            ).fetchone()
            cache_id = existing["cache_id"] if existing else f"cache_{uuid.uuid4().hex[:12]}"
            created_at = int(existing["created_at"]) if existing else now
            if not usb_serial and existing:
                usb_serial = str(existing["usb_serial"] or "")
            if not sim_env_path and existing:
                sim_env_path = str(existing["sim_env_path"] or "")
            if not puf_fingerprint and existing:
                puf_fingerprint = str(existing["puf_fingerprint"] or "")
            self._conn.execute(
                """
                INSERT INTO device_cache (
                    cache_id, owner_name, device_number, credential_id,
                    puf_fingerprint, transport, chip_model, port,
                    usb_serial, sim_env_path, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(credential_id) DO UPDATE SET
                    owner_name = excluded.owner_name,
                    device_number = excluded.device_number,
                    puf_fingerprint = COALESCE(NULLIF(excluded.puf_fingerprint, ''), device_cache.puf_fingerprint),
                    transport = excluded.transport,
                    chip_model = excluded.chip_model,
                    port = COALESCE(NULLIF(excluded.port, ''), device_cache.port),
                    usb_serial = COALESCE(NULLIF(excluded.usb_serial, ''), device_cache.usb_serial),
                    sim_env_path = COALESCE(NULLIF(excluded.sim_env_path, ''), device_cache.sim_env_path),
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (
                    cache_id,
                    owner_name.strip(),
                    device_number.strip(),
                    credential_id.strip(),
                    puf_fingerprint,
                    t_clean,
                    chip_model,
                    port,
                    usb_serial,
                    sim_env_path,
                    s_clean,
                    created_at,
                    now,
                ),
            )
            self.write_state_snapshot()
        self.log_audit(
            "CACHE_ENTRY_SAVED",
            "admin",
            "success",
            target_id=cache_id,
            details={"credential_id": credential_id, "owner_name": owner_name, "device_number": device_number},
        )
        return self.get_device_cache_by_credential(credential_id)  # type: ignore[return-value]

    def list_device_cache(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT dc.*,
                       c.device_label AS cred_device_label,
                       c.last_counter AS last_counter,
                       c.status AS cred_status
                FROM device_cache dc
                LEFT JOIN credentials c ON c.credential_id = dc.credential_id
                ORDER BY dc.updated_at DESC, dc.created_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_device_cache(self, cache_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM device_cache WHERE cache_id = ?", (cache_id,)).fetchone()
        return self._row_to_dict(row)

    def get_device_cache_by_credential(self, credential_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM device_cache WHERE credential_id = ?", (credential_id,)
            ).fetchone()
        return self._row_to_dict(row)

    def delete_device_cache(self, cache_id: str, *, purge_credential: bool = False) -> dict[str, Any] | None:
        with self._lock:
            entry = self.get_device_cache(cache_id)
            if not entry:
                return None
            cred_id = entry["credential_id"]
            if purge_credential and self.get_credential(cred_id):
                self.delete_credential_permanently(cred_id)
                return entry
            self._conn.execute("DELETE FROM device_cache WHERE cache_id = ?", (cache_id,))
            self.write_state_snapshot()
        self.log_audit(
            "CACHE_ENTRY_DELETED",
            "admin",
            "success",
            target_id=cache_id,
            details={"credential_id": entry["credential_id"]},
        )
        return entry

    def delete_credential_permanently(self, credential_id: str) -> dict[str, Any] | None:
        with self._lock:
            cred = self.get_credential(credential_id)
            cache_entry = self.get_device_cache_by_credential(credential_id)
            if not cred and not cache_entry:
                return None
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                if cred:
                    uid = cred["user_id"]
                    self._conn.execute(
                        "DELETE FROM auth_codes WHERE transaction_id IN (SELECT transaction_id FROM auth_transactions WHERE credential_id = ?)",
                        (credential_id,),
                    )
                    self._conn.execute("DELETE FROM auth_transactions WHERE credential_id = ?", (credential_id,))
                    self._conn.execute("DELETE FROM host_pairings WHERE credential_id = ?", (credential_id,))
                    self._conn.execute("DELETE FROM credentials WHERE credential_id = ?", (credential_id,))
                    rem = self._conn.execute(
                        "SELECT COUNT(*) FROM credentials WHERE user_id = ?", (uid,)
                    ).fetchone()[0]
                    if rem == 0:
                        rem_tx = self._conn.execute(
                            "SELECT COUNT(*) FROM auth_transactions WHERE user_id = ?", (uid,)
                        ).fetchone()[0]
                        if rem_tx == 0:
                            self._conn.execute("DELETE FROM auth_codes WHERE user_id = ?", (uid,))
                            self._conn.execute("DELETE FROM access_tokens WHERE user_id = ?", (uid,))
                            self._conn.execute("DELETE FROM users WHERE user_id = ?", (uid,))
                self._conn.execute("DELETE FROM device_cache WHERE credential_id = ?", (credential_id,))
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            self.write_state_snapshot()
        self.log_audit(
            "CREDENTIAL_DELETED",
            "admin",
            "success",
            target_id=credential_id,
            details={"cache_id": cache_entry["cache_id"] if cache_entry else None},
        )
        return {
            "credential_id": credential_id,
            "cache_entry": cache_entry,
            "credential": cred,
        }

    def backfill_device_cache_if_needed(self) -> int:
        import hashlib
        from btp3_proto.signatures import b64url_decode

        with self._lock:
            if self.has_system_state("cache_initialized"):
                return 0
            creds = self.list_credentials()
            count = 0
            for c in creds:
                if c["status"] != "active":
                    continue
                if self.get_device_cache_by_credential(c["credential_id"]):
                    continue
                try:
                    puf_fp = hashlib.sha256(b64url_decode(c["device_public_key"])).hexdigest()[:16]
                except Exception:
                    puf_fp = ""
                lbl = str(c["device_label"] or c["credential_id"])
                dev_num = lbl.split(" (", 1)[0] if " (" in lbl else lbl
                is_virt = "virtual" in lbl.lower() or c["credential_id"].startswith("cred_esp32_demo_")
                self.upsert_device_cache(
                    owner_name=str(c.get("display_name") or "User"),
                    device_number=dev_num,
                    credential_id=c["credential_id"],
                    puf_fingerprint=puf_fp,
                    transport="virtual" if is_virt else "usb",
                    chip_model="ESP32-D0WDQ6",
                    status=c["status"],
                )
                count += 1
            self.set_system_state("cache_initialized", True)
            self.write_state_snapshot()
            return count

    def build_system_snapshot(self) -> dict[str, Any]:
        with self._lock:
            rows = self._conn.execute("SELECT state_key, state_json, updated_at FROM system_state").fetchall()
            state_map: dict[str, Any] = {}
            for r in rows:
                try:
                    state_map[r["state_key"]] = json.loads(r["state_json"])
                except Exception:
                    state_map[r["state_key"]] = r["state_json"]
            cache_entries = self.list_device_cache()
            creds = [
                {
                    "credential_id": c["credential_id"],
                    "display_name": c["display_name"],
                    "device_label": c["device_label"],
                    "status": c["status"],
                    "last_counter": c["last_counter"],
                }
                for c in self.list_credentials()
            ]
        return {
            "saved_at": int(time.time()),
            "cached_devices": cache_entries,
            "credentials": creds,
            "system_state": state_map,
        }

    def write_state_snapshot(self, extra_state: dict[str, Any] | None = None) -> dict[str, Any]:
        snap = self.build_system_snapshot()
        if extra_state:
            snap.update(extra_state)
        if self.snapshot_path is not None:
            tmp_path = self.snapshot_path.with_suffix(".json.tmp")
            tmp_path.write_text(json.dumps(snap, indent=2, sort_keys=True), encoding="utf-8")
            os.replace(tmp_path, self.snapshot_path)
        return snap

    # --- Systematic Architecture Protocol Logs ---
    def log_protocol_event(
        self,
        *,
        stage: str,
        layer: str,
        source_component: str,
        target_component: str,
        channel: str,
        message_type: str,
        summary: str,
        trace_id: str = "",
        discovery_session_id: str = "",
        transaction_id: str = "",
        credential_id: str = "",
        outcome: str = "ok",
        duration_ms: float | None = None,
        payload: dict[str, Any] | None = None,
        created_at_ns: int | None = None,
        timestamp_iso: str | None = None,
        log_id: str | None = None,
    ) -> str:
        ns = int(created_at_ns) if created_at_ns is not None else time.time_ns()
        ts_iso = str(timestamp_iso or _format_ns_iso(ns))
        lid = str(log_id or f"pl_{uuid.uuid4().hex[:20]}")
        eff_trace = str(trace_id or discovery_session_id or transaction_id or lid)
        payload_json = _sanitize_protocol_payload(payload)
        with self._lock:
            self._conn.execute(
                """
                INSERT OR IGNORE INTO protocol_logs (
                    log_id, trace_id, discovery_session_id, transaction_id, credential_id,
                    stage, layer, source_component, target_component, channel,
                    message_type, outcome, duration_ms, summary, payload_json,
                    timestamp_iso, created_at_ns
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lid,
                    eff_trace,
                    str(discovery_session_id or ""),
                    str(transaction_id or ""),
                    str(credential_id or ""),
                    str(stage or "system"),
                    str(layer or "system"),
                    str(source_component or ""),
                    str(target_component or ""),
                    str(channel or ""),
                    str(message_type or ""),
                    str(outcome or "ok"),
                    float(duration_ms) if duration_ms is not None else None,
                    str(summary or ""),
                    payload_json,
                    ts_iso,
                    ns,
                ),
            )
            # Keep bounded rolling history (2000 latest entries)
            row = self._conn.execute("SELECT COUNT(*) AS cnt FROM protocol_logs").fetchone()
            if row and int(row["cnt"]) > 2400:
                self._conn.execute(
                    """
                    DELETE FROM protocol_logs
                    WHERE seq NOT IN (
                        SELECT seq FROM protocol_logs ORDER BY seq DESC LIMIT 2000
                    )
                    """
                )
        return lid

    def _hydrate_protocol_row(self, row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        try:
            d["payload"] = json.loads(d.pop("payload_json", "{}") or "{}")
        except Exception:
            d["payload"] = {}
        return d

    def list_protocol_events(
        self,
        *,
        limit: int = 200,
        trace_id: str | None = None,
        stage: str | None = None,
        layer: str | None = None,
        outcome: str | None = None,
        search: str | None = None,
        since_seq: int | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if trace_id:
            clauses.append("(trace_id = ? OR discovery_session_id = ? OR transaction_id = ?)")
            params.extend([trace_id, trace_id, trace_id])
        if stage:
            clauses.append("stage = ?")
            params.append(stage)
        if layer:
            clauses.append("layer = ?")
            params.append(layer)
        if outcome:
            if outcome == "error":
                clauses.append("outcome IN ('error', 'failure', 'failed')")
            else:
                clauses.append("outcome = ?")
                params.append(outcome)
        if since_seq is not None and since_seq > 0:
            clauses.append("seq > ?")
            params.append(int(since_seq))
        if search:
            q = f"%{search.strip()}%"
            clauses.append(
                "(trace_id LIKE ? OR discovery_session_id LIKE ? OR transaction_id LIKE ? OR "
                "credential_id LIKE ? OR message_type LIKE ? OR summary LIKE ? OR payload_json LIKE ? OR "
                "source_component LIKE ? OR target_component LIKE ?)"
            )
            params.extend([q, q, q, q, q, q, q, q, q])
        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = f"SELECT * FROM protocol_logs {where_sql} ORDER BY created_at_ns DESC, seq DESC LIMIT ?"
        params.append(max(1, min(int(limit), 500)))
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [self._hydrate_protocol_row(r) for r in rows]

    def get_latest_protocol_seq(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COALESCE(MAX(seq), 0) AS m FROM protocol_logs").fetchone()
            return int(row["m"]) if row else 0

    def list_protocol_traces(
        self,
        *,
        limit: int = 25,
        kind_filter: str = "all",
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            trace_rows = self._conn.execute(
                """
                SELECT trace_id, MAX(created_at_ns) AS max_ns, MIN(created_at_ns) AS min_ns, COUNT(*) AS step_count
                FROM protocol_logs
                WHERE trace_id != ''
                GROUP BY trace_id
                ORDER BY max_ns DESC
                LIMIT ?
                """,
                (max(1, min(int(limit) * 3, 150)),),
            ).fetchall()

            traces: list[dict[str, Any]] = []
            search_low = (search or "").strip().lower()
            for tr in trace_rows:
                tid = str(tr["trace_id"])
                step_rows = self._conn.execute(
                    """
                    SELECT * FROM protocol_logs
                    WHERE trace_id = ?
                    ORDER BY created_at_ns ASC, seq ASC
                    """,
                    (tid,),
                ).fetchall()
                steps = [self._hydrate_protocol_row(sr) for sr in step_rows]
                if not steps:
                    continue

                if tid.startswith("ds_"):
                    kind = "signin"
                elif tid.startswith("probe_"):
                    kind = "scan"
                elif tid.startswith("enr_"):
                    kind = "enroll"
                elif tid.startswith("sync_") or tid.startswith("rot_"):
                    kind = "key_sync"
                else:
                    first_stage = steps[0].get("stage", "system")
                    kind = "signin" if first_stage in ("authorize", "auth_challenge", "auth_verify", "oidc_token") else first_stage

                if kind_filter == "signin" and kind != "signin":
                    continue
                if kind_filter == "errors" and not any(s["outcome"] in ("error", "failure", "failed") for s in steps):
                    continue
                if kind_filter in ("scan", "enroll", "key_sync") and kind != kind_filter:
                    continue

                ds = self.get_discovery_session(tid) if tid.startswith("ds_") else None
                tx = None
                for s in reversed(steps):
                    if s.get("transaction_id"):
                        tx = self.get_auth_transaction(str(s["transaction_id"]))
                        if tx:
                            break
                if tx is None and ds and ds.get("selected_transaction_id"):
                    tx = self.get_auth_transaction(str(ds["selected_transaction_id"]))

                cred_id = next((s["credential_id"] for s in reversed(steps) if s.get("credential_id")), "") or (
                    tx["credential_id"] if tx else ""
                )
                cred = self.get_credential(cred_id) if cred_id else None
                user = self.get_user(cred["user_id"]) if cred else (self.get_user(tx["user_id"]) if tx else None)
                cached = self.get_device_cache_by_credential(cred_id) if cred_id else None
                client = self.get_oidc_client(ds["client_id"]) if ds else None

                hw_ms: float | None = None
                counter: int | None = None
                port = ""
                challenge_msg_count = 0
                has_token_issued = False
                for s in steps:
                    p = s.get("payload") or {}
                    if s["message_type"] in ("UART_FRAME_RX:AUTH_RESPONSE", "AUTH_RESPONSE_RECEIVED"):
                        if s.get("duration_ms") is not None:
                            hw_ms = s["duration_ms"]
                        if isinstance(p.get("monotonic_counter"), int):
                            counter = p["monotonic_counter"]
                    if not port and isinstance(p.get("port"), str) and p["port"]:
                        port = p["port"]
                    if s["message_type"] == "CHALLENGE_BUILT_AND_HPKE_SEALED":
                        challenge_msg_count += 1
                    if s["message_type"] == "OIDC_TOKEN_EXCHANGE" and s["outcome"] in ("ok", "success"):
                        has_token_issued = True

                if ds:
                    trace_status = "completed" if has_token_issued or ds["status"] == "completed" else ds["status"]
                elif any(s["outcome"] in ("error", "failure", "failed") for s in steps):
                    trace_status = "failed"
                else:
                    trace_status = "ok"

                min_ns = int(tr["min_ns"])
                max_ns = int(tr["max_ns"])
                total_ms = round((max_ns - min_ns) / 1_000_000.0, 2)

                trace_obj = {
                    "trace_id": tid,
                    "kind": kind,
                    "status": trace_status,
                    "discovery_session_id": ds["discovery_session_id"] if ds else "",
                    "transaction_id": tx["transaction_id"] if tx else next((s["transaction_id"] for s in reversed(steps) if s.get("transaction_id")), ""),
                    "client_id": ds["client_id"] if ds else "",
                    "client_name": client["client_name"] if client else (ds["client_id"] if ds else ""),
                    "user_name": user["display_name"] if user else (cached["owner_name"] if cached else ""),
                    "credential_id": cred_id,
                    "device_label": cred["device_label"] if cred else (cached["device_number"] if cached else ""),
                    "port": port or (cached["port"] if cached else ""),
                    "started_iso": steps[0]["timestamp_iso"],
                    "updated_iso": steps[-1]["timestamp_iso"],
                    "started_ns": min_ns,
                    "updated_ns": max_ns,
                    "total_duration_ms": total_ms,
                    "hw_duration_ms": hw_ms,
                    "monotonic_counter": counter,
                    "has_challenge": challenge_msg_count > 0,
                    "has_token_issued": has_token_issued,
                    "step_count": len(steps),
                    "steps": steps,
                }
                if search_low:
                    blob = json.dumps(trace_obj, separators=(",", ":")).lower()
                    if search_low not in blob:
                        continue
                traces.append(trace_obj)
                if len(traces) >= limit:
                    break
            return traces

    def get_live_auth_state(self) -> dict[str, Any]:
        now = int(time.time())
        with self._lock:
            active_ds_rows = self._conn.execute(
                """
                SELECT discovery_session_id, client_id, status, selected_transaction_id, created_at, expires_at
                FROM discovery_sessions
                WHERE status IN ('pending', 'discovered', 'authenticating') AND expires_at >= ?
                ORDER BY created_at DESC
                LIMIT 10
                """,
                (now,),
            ).fetchall()
            pending_tx_rows = self._conn.execute(
                """
                SELECT transaction_id, credential_id, user_id, discovery_session_id, created_at, expires_at
                FROM auth_transactions
                WHERE status = 'pending' AND expires_at >= ?
                ORDER BY created_at DESC
                LIMIT 10
                """,
                (now,),
            ).fetchall()
            total_events = int(self._conn.execute("SELECT COUNT(*) AS c FROM protocol_logs").fetchone()["c"])
            signin_traces = int(
                self._conn.execute(
                    "SELECT COUNT(DISTINCT trace_id) AS c FROM protocol_logs WHERE trace_id LIKE 'ds_%'"
                ).fetchone()["c"]
            )
            latest_hw_row = self._conn.execute(
                """
                SELECT duration_ms, payload_json, timestamp_iso, credential_id
                FROM protocol_logs
                WHERE message_type = 'UART_FRAME_RX:AUTH_RESPONSE'
                ORDER BY seq DESC
                LIMIT 1
                """
            ).fetchone()

        active_sessions: list[dict[str, Any]] = []
        for r in active_ds_rows:
            item = dict(r)
            client = self.get_oidc_client(item["client_id"])
            item["client_name"] = client["client_name"] if client else item["client_id"]
            item["expires_in_s"] = max(0, int(item["expires_at"]) - now)
            active_sessions.append(item)

        pending_txs: list[dict[str, Any]] = []
        for r in pending_tx_rows:
            item = dict(r)
            user = self.get_user(item["user_id"])
            cred = self.get_credential(item["credential_id"])
            item["user_name"] = user["display_name"] if user else ""
            item["device_label"] = cred["device_label"] if cred else item["credential_id"]
            item["expires_in_s"] = max(0, int(item["expires_at"]) - now)
            pending_txs.append(item)

        latest_hw = None
        if latest_hw_row:
            try:
                p = json.loads(latest_hw_row["payload_json"] or "{}")
            except Exception:
                p = {}
            latest_hw = {
                "duration_ms": latest_hw_row["duration_ms"],
                "monotonic_counter": p.get("monotonic_counter"),
                "result_code": p.get("result_code"),
                "credential_id": latest_hw_row["credential_id"],
                "timestamp_iso": latest_hw_row["timestamp_iso"],
            }

        return {
            "authenticating_now": len(pending_txs) > 0 or any(s["status"] == "authenticating" for s in active_sessions),
            "discovery_open_now": len(active_sessions) > 0,
            "active_sessions": active_sessions,
            "pending_transactions": pending_txs,
            "total_events": total_events,
            "signin_traces": signin_traces,
            "latest_hardware": latest_hw,
        }

    def clear_protocol_logs(self) -> int:
        with self._lock:
            cur = self._conn.execute("DELETE FROM protocol_logs")
            return int(cur.rowcount or 0)
