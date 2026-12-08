"""IDP Verification Service: verifies device PUF signatures, enforces single-use/expiry/revocation, mints OIDC auth codes."""

from __future__ import annotations

import time
from typing import Any

from btp3_proto.signatures import b64url_decode, public_key_from_raw, verify_p256_raw
from database.db import IDPDatabase


class VerificationService:
    def __init__(self, db: IDPDatabase):
        self.db = db

    def verify_auth_response(self, msg: dict[str, Any]) -> dict[str, Any]:
        payload = msg.get("payload", {})
        tx_id = payload.get("transaction_id") or msg.get("transaction_id")
        cred_id = payload.get("credential_id")
        device_sig_b64 = payload.get("device_signature")
        counter = payload.get("monotonic_counter")
        result_code = payload.get("result_code", "OK")

        if not tx_id or not cred_id:
            return {"status": "failed", "reason": "missing_fields"}

        now = int(time.time())
        tx_preview = self.db.get_auth_transaction(str(tx_id))
        dsid_preview = str((tx_preview or {}).get("discovery_session_id") or "")
        self.db.log_protocol_event(
            stage="auth_verify",
            layer="wss",
            source_component="Local Authenticator",
            target_component="IDP Server",
            channel="TLS 1.3 WSS",
            message_type="AUTH_RESPONSE_RECEIVED",
            summary=f"IDP received AUTH_RESPONSE for {cred_id} (result={result_code}, counter={counter})",
            trace_id=dsid_preview or str(tx_id),
            discovery_session_id=dsid_preview,
            transaction_id=str(tx_id),
            credential_id=str(cred_id),
            outcome="ok" if result_code == "OK" else "error",
            payload={
                "transaction_id": tx_id,
                "credential_id": cred_id,
                "result_code": result_code,
                "monotonic_counter": counter,
                "device_signature_b64": device_sig_b64 or "",
            },
        )

        tx, err = self.db.try_consume_pending_transaction(tx_id, now)
        if not tx:
            self.db.log_audit("AUTH_VERIFY_REJECTED", "idp", "failure", target_id=tx_id, details={"reason": err})
            self.db.log_protocol_event(
                stage="auth_verify",
                layer="idp",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="SQLite BEGIN IMMEDIATE",
                message_type="AUTH_VERIFY_FAILED",
                summary=f"Rejected AUTH_RESPONSE for tx={tx_id}: {err}",
                trace_id=dsid_preview or str(tx_id),
                discovery_session_id=dsid_preview,
                transaction_id=str(tx_id),
                credential_id=str(cred_id),
                outcome="error",
                payload={"reason": err},
            )
            return {"status": "failed", "transaction_id": tx_id, "reason": err}

        def _fail(reason: str) -> dict[str, Any]:
            self.db.finalize_transaction_result(tx_id, False, reason)
            dsid = tx.get("discovery_session_id")
            if dsid:
                ds = self.db.get_discovery_session(dsid)
                if ds and ds["status"] != "completed":
                    self.db.update_discovery_session(
                        dsid,
                        status="failed",
                        error_message=reason,
                    )
            self.db.log_audit(
                "AUTH_VERIFY_FAILED",
                "idp",
                "failure",
                actor_id=cred_id,
                target_id=tx_id,
                details={"reason": reason},
            )
            self.db.log_protocol_event(
                stage="auth_verify",
                layer="idp",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="IDP Verification Gate",
                message_type="AUTH_VERIFY_FAILED",
                summary=f"Hardware signature/gate verification failed for {cred_id}: {reason}",
                trace_id=str(dsid or tx_id),
                discovery_session_id=str(dsid or ""),
                transaction_id=str(tx_id),
                credential_id=str(cred_id),
                outcome="error",
                payload={"reason": reason, "monotonic_counter": counter, "result_code": result_code},
            )
            return {"status": "failed", "transaction_id": tx_id, "reason": reason}

        if result_code != "OK" or not device_sig_b64:
            return _fail(f"device_error:{result_code}")

        if tx["credential_id"] != cred_id:
            return _fail("credential_id_mismatch")

        user = self.db.get_user(tx["user_id"])
        cred = self.db.get_credential(cred_id)
        pairing = self.db.get_host_pairing(tx["host_key_id"])
        lae = self.db.get_authenticator_instance(tx["lae_key_id"])

        if not user or user["status"] != "active":
            return _fail("user_inactive")
        if not cred or cred["status"] != "active":
            return _fail("credential_revoked_or_inactive")
        if not pairing or pairing["status"] != "active":
            return _fail("host_pairing_revoked")
        if not lae or lae["key_status"] != "active":
            return _fail("lae_revoked")

        try:
            challenge_bytes = b64url_decode(tx["challenge_bytes_b64"])
            device_pk = public_key_from_raw(b64url_decode(cred["device_public_key"]))
            device_sig = b64url_decode(device_sig_b64)
        except Exception:
            return _fail("malformed_crypto_fields")

        if not verify_p256_raw(device_pk, challenge_bytes, device_sig):
            return _fail("invalid_device_signature")

        if isinstance(counter, bool) or not isinstance(counter, int) or counter <= cred["last_counter"]:
            return _fail("monotonic_counter_regression")
        prev_counter = int(cred["last_counter"])
        self.db.update_credential_counter(cred_id, counter)

        self.db.finalize_transaction_result(tx_id, True)
        self.db.touch_host_pairing_used(tx["host_key_id"])

        auth_code = None
        dsid = tx.get("discovery_session_id")
        if dsid:
            ds = self.db.get_discovery_session(dsid)
            if ds:
                auth_code = self.db.create_auth_code(
                    transaction_id=tx_id,
                    client_id=ds["client_id"],
                    user_id=tx["user_id"],
                    redirect_uri=ds["redirect_uri"],
                    code_challenge=ds["code_challenge"],
                    code_challenge_method=ds["code_challenge_method"],
                    nonce=ds["oidc_nonce"],
                    scope=ds["scope"],
                )
                self.db.update_discovery_session(dsid, status="completed", auth_code=auth_code)

        self.db.log_protocol_event(
            stage="auth_verify",
            layer="crypto",
            source_component="IDP Server",
            target_component="Relying Party",
            channel="IDP Verification + OIDC Code",
            message_type="AUTH_VERIFY_AND_CODE_MINTED",
            summary=(
                f"Verified P-256 hardware signature S_DEV & counter {prev_counter}->{counter}; "
                "minted single-use OIDC auth_code"
            ),
            trace_id=str(dsid or tx_id),
            discovery_session_id=str(dsid or ""),
            transaction_id=str(tx_id),
            credential_id=str(cred_id),
            outcome="ok",
            payload={
                "puf_signature_verified": True,
                "counter_before": prev_counter,
                "counter_after": counter,
                "host_key_id": tx["host_key_id"],
                "idp_signing_kid": tx["idp_signing_kid"],
                "user_id": tx["user_id"],
                "auth_code_prefix": f"{auth_code[:12]}..." if auth_code else "",
                "auth_result_status": "ok",
            },
        )
        self.db.log_audit(
            "AUTH_VERIFY_SUCCESS",
            "idp",
            "success",
            actor_id=tx["user_id"],
            target_id=tx_id,
            details={"credential_id": cred_id, "host_key_id": tx["host_key_id"]},
        )
        return {
            "status": "ok",
            "transaction_id": tx_id,
            "user_id": tx["user_id"],
            "auth_code": auth_code,
        }
