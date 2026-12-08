"""IDP Challenge Service: builds canonical CBOR challenges, signs with SK_IDP_SIG, seals with HPKE to PK_LAE."""

from __future__ import annotations

import hashlib
import os
import time
import uuid
from typing import Any

from app.config import IDPConfig
from app.key_manager import IDPKeyManager
from btp3_proto import cbor, hpke
from btp3_proto.signatures import b64url_decode, b64url_encode
from database.db import IDPDatabase
from discovery.service import AgentHub


class ChallengeError(Exception):
    """Raised when challenge creation or dispatch fails."""


class ChallengeService:
    def __init__(self, config: IDPConfig, db: IDPDatabase, keys: IDPKeyManager, hub: AgentHub):
        self.config = config
        self.db = db
        self.keys = keys
        self.hub = hub

    def initiate_challenge_for_choice(self, discovery_session_id: str, choice_id: str) -> dict[str, Any]:
        now = int(time.time())
        ds, err = self.db.try_claim_discovery_session_for_auth(discovery_session_id, now)
        if not ds:
            raise ChallengeError(err or "Invalid discovery session")

        selected = None
        for ch in ds["choices"]:
            if ch["choice_id"] == choice_id:
                selected = ch
                break
        if not selected:
            self.db.update_discovery_session(discovery_session_id, status="discovered")
            raise ChallengeError("Selected credential choice not found in discovery session")

        cred_id = selected["_credential_id"]
        host_key_id = selected["_host_key_id"]
        lae_key_id = selected["_lae_key_id"]
        user_id = selected["_user_id"]

        # Re-check active status before issuing challenge
        user = self.db.get_user(user_id)
        cred = self.db.get_credential(cred_id)
        pairing = self.db.get_host_pairing(host_key_id)
        lae = self.db.get_authenticator_instance(lae_key_id)
        if (
            not user
            or user["status"] != "active"
            or not cred
            or cred["status"] != "active"
            or not pairing
            or pairing["status"] != "active"
            or not lae
            or lae["key_status"] != "active"
        ):
            self.db.update_discovery_session(discovery_session_id, status="discovered")
            raise ChallengeError("Account, credential, or host pairing is no longer active")

        agent_sess = None
        if ds.get("agent_session_id"):
            agent_sess = self.hub.get_session(ds["agent_session_id"])
        if not agent_sess:
            agent_sess = self.hub.find_session_for_binding(cred_id, lae_key_id, host_key_id)
        if not agent_sess:
            self.db.update_discovery_session(discovery_session_id, status="discovered")
            raise ChallengeError("Local Authenticator WebSocket session is not connected")

        tx_id = f"tx_{uuid.uuid4().hex}"
        nonce = os.urandom(32)
        nonce_hash = hashlib.sha256(nonce).hexdigest()
        issued_at = now
        expires_at = now + self.config.challenge_ttl_seconds
        idp_kid = self.keys.active_challenge_kid

        self.db.log_protocol_event(
            stage="auth_challenge",
            layer="browser",
            source_component="Browser UI",
            target_component="IDP Server",
            channel="HTTPS POST /select",
            message_type="AUTH_CHOICE_SELECTED",
            summary=f"User selected '{selected.get('display_name') or selected.get('device_label') or choice_id}' for authentication",
            trace_id=discovery_session_id,
            discovery_session_id=discovery_session_id,
            transaction_id=tx_id,
            credential_id=cred_id,
            outcome="ok",
            payload={
                "choice_id": choice_id,
                "display_name": selected.get("display_name", ""),
                "device_label": selected.get("device_label", ""),
                "port": selected.get("port", ""),
                "transport": selected.get("transport", ""),
                "host_key_id": host_key_id,
                "lae_key_id": lae_key_id,
            },
        )

        challenge_obj = {
            "protocol_version": 1,
            "message_type": "AUTH_CHALLENGE",
            "credential_id": cred_id,
            "transaction_id": tx_id,
            "nonce": nonce,
            "issuer": self.config.issuer,
            "rp_client_id": ds["client_id"],
            "issued_at": issued_at,
            "expires_at": expires_at,
            "host_key_id": host_key_id,
            "idp_signing_kid": idp_kid,
        }
        challenge_bytes = cbor.encode_challenge(challenge_obj)
        idp_sig, used_kid = self.keys.sign_challenge(challenge_bytes)

        # Signed package serialized deterministically before HPKE encryption
        signed_package = cbor.dumps(
            {
                1: challenge_bytes,
                2: idp_sig,
                3: used_kid,
            }
        )

        pk_lae = b64url_decode(lae["lae_public_key"])
        hpke_info = f"BTP3-LAE-HPKE-V1|{lae_key_id}".encode("utf-8")
        hpke_aad = f"{cred_id}|{tx_id}".encode("utf-8")
        sealed = hpke.seal_base(pk_lae, hpke_info, hpke_aad, signed_package)

        self.db.create_auth_transaction(
            transaction_id=tx_id,
            client_id=ds["client_id"],
            credential_id=cred_id,
            user_id=user_id,
            host_key_id=host_key_id,
            lae_key_id=lae_key_id,
            nonce_hash=nonce_hash,
            challenge_bytes_b64=b64url_encode(challenge_bytes),
            idp_signing_kid=used_kid,
            issued_at=issued_at,
            expires_at=expires_at,
            discovery_session_id=discovery_session_id,
        )
        self.db.update_discovery_session(
            discovery_session_id,
            status="authenticating",
            selected_transaction_id=tx_id,
        )

        msg_id = f"msg_{uuid.uuid4().hex[:16]}"
        ws_msg = {
            "protocol_version": 1,
            "message_type": "AUTH_CHALLENGE_PACKAGE",
            "message_id": msg_id,
            "transaction_id": tx_id,
            "issued_at": issued_at,
            "payload": {
                "discovery_session_id": discovery_session_id,
                "credential_id": cred_id,
                "transaction_id": tx_id,
                "host_key_id": host_key_id,
                "lae_key_id": lae_key_id,
                "hpke_suite": "DHKEM(X25519,HKDF-SHA256)/HKDF-SHA256/AES-128-GCM",
                "enc": b64url_encode(sealed.enc),
                "ciphertext": b64url_encode(sealed.ciphertext),
            },
        }
        challenge_sha256 = hashlib.sha256(challenge_bytes).hexdigest()
        try:
            agent_sess.send_json(ws_msg)
        except Exception as exc:
            self.db.finalize_transaction_result(tx_id, False, f"dispatch_failed:{type(exc).__name__}")
            self.db.update_discovery_session(discovery_session_id, status="discovered")
            self.db.log_audit(
                "CHALLENGE_DISPATCH_FAILED",
                "idp",
                "failure",
                actor_id=ds["client_id"],
                target_id=tx_id,
                details={"reason": str(exc)},
            )
            self.db.log_protocol_event(
                stage="auth_challenge",
                layer="wss",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="TLS 1.3 WSS",
                message_type="CHALLENGE_DISPATCH_FAILED",
                summary=f"Failed sending AUTH_CHALLENGE_PACKAGE for {cred_id}: {exc}",
                trace_id=discovery_session_id,
                discovery_session_id=discovery_session_id,
                transaction_id=tx_id,
                credential_id=cred_id,
                outcome="error",
                payload={"error": str(exc), "ws_message_id": msg_id},
            )
            raise ChallengeError("Failed to deliver challenge to Local Authenticator over WSS") from exc

        self.db.log_protocol_event(
            stage="auth_challenge",
            layer="crypto",
            source_component="IDP Server",
            target_component="Local Authenticator",
            channel="TLS 1.3 WSS + HPKE",
            message_type="CHALLENGE_BUILT_AND_HPKE_SEALED",
            summary=(
                f"IDP built 11-field CBOR challenge ({len(challenge_bytes)}B), signed with {used_kid}, "
                f"and sealed HPKE package to {lae_key_id}"
            ),
            trace_id=discovery_session_id,
            discovery_session_id=discovery_session_id,
            transaction_id=tx_id,
            credential_id=cred_id,
            outcome="ok",
            payload={
                "ws_message_id": msg_id,
                "agent_session_id": agent_sess.agent_session_id,
                "challenge_fields": {
                    "protocol_version": 1,
                    "message_type": "AUTH_CHALLENGE",
                    "credential_id": cred_id,
                    "transaction_id": tx_id,
                    "nonce_hex": nonce.hex(),
                    "nonce_sha256": nonce_hash,
                    "issuer": self.config.issuer,
                    "rp_client_id": ds["client_id"],
                    "issued_at": issued_at,
                    "expires_at": expires_at,
                    "host_key_id": host_key_id,
                    "idp_signing_kid": used_kid,
                },
                "challenge_cbor_len_bytes": len(challenge_bytes),
                "challenge_cbor_sha256": challenge_sha256,
                "challenge_cbor_b64": b64url_encode(challenge_bytes),
                "idp_signing_kid": used_kid,
                "idp_signature_b64": b64url_encode(idp_sig),
                "hpke_suite": "DHKEM(X25519,HKDF-SHA256)/HKDF-SHA256/AES-128-GCM",
                "hpke_info": hpke_info.decode("utf-8"),
                "hpke_aad": hpke_aad.decode("utf-8"),
                "lae_key_id": lae_key_id,
                "hpke_enc_b64": b64url_encode(sealed.enc),
                "hpke_ciphertext_len_bytes": len(sealed.ciphertext),
                "hpke_ciphertext_b64": b64url_encode(sealed.ciphertext),
            },
        )
        self.db.log_audit(
            "CHALLENGE_ISSUED",
            "idp",
            "success",
            actor_id=ds["client_id"],
            target_id=tx_id,
            details={"credential_id": cred_id, "lae_key_id": lae_key_id, "idp_signing_kid": used_kid},
        )
        return {"transaction_id": tx_id, "expires_at": expires_at}
