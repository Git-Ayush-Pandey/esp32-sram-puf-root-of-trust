"""IDP security, OIDC+PKCE, replay, expiry, revocation, rotation, and audit tests."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared-protocol" / "python"))
sys.path.insert(0, str(ROOT / "idp-server"))

from app.config import IDPConfig
from app.server import IDPServerRuntime
from btp3_proto import cbor
from btp3_proto.signatures import b64url_encode, generate_p256_keypair, public_key_to_raw, sign_p256_raw


class TestIDPAndSecurity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp_p = Path(self.tmp.name)
        self.cfg = IDPConfig(
            http_port=0,
            wss_port=0,
            use_tls=False,
            db_path=str(tmp_p / "idp.sqlite3"),
            keys_dir=str(tmp_p / "keys"),
            certs_dir=str(tmp_p / "certs"),
        )
        self.idp = IDPServerRuntime(self.cfg)
        self.idp.start()
        self.idp.db.upsert_oidc_client(
            client_id="rp-1",
            client_name="Test RP",
            redirect_uris=["http://127.0.0.1:9999/cb"],
        )

    def tearDown(self):
        self.idp.stop()
        self.tmp.cleanup()

    def test_oidc_discovery_and_pkce_enforcement(self):
        r = requests.get(f"{self.cfg.issuer}/.well-known/openid-configuration", timeout=5)
        self.assertEqual(r.status_code, 200)
        self.assertIn("S256", r.json()["code_challenge_methods_supported"])

        # Bad redirect URI must NOT redirect (400)
        r_bad = requests.get(
            f"{self.cfg.issuer}/authorize",
            params={
                "client_id": "rp-1",
                "redirect_uri": "https://evil.example/cb",
                "response_type": "code",
                "scope": "openid",
                "state": "s1",
                "nonce": "n1",
                "code_challenge": "abc",
                "code_challenge_method": "S256",
            },
            allow_redirects=False,
            timeout=5,
        )
        self.assertEqual(r_bad.status_code, 400)

    def test_replay_expiry_revocation_and_key_rotation(self):
        user = self.idp.db.create_user("Bob")
        dev_sk, dev_pk = generate_p256_keypair()
        _, lae_pk = __import__("btp3_proto.hpke", fromlist=["generate_x25519_keypair"]).generate_x25519_keypair()
        _, host_pk = generate_p256_keypair()

        cred = self.idp.db.create_credential(
            user_id=user["user_id"],
            device_public_key_b64=b64url_encode(public_key_to_raw(dev_pk)),
            device_label="Test ESP32",
        )
        lae = self.idp.db.register_authenticator_instance(lae_public_key_b64=b64url_encode(lae_pk))
        pairing = self.idp.db.create_host_pairing(
            credential_id=cred["credential_id"],
            lae_key_id=lae["lae_key_id"],
            host_public_key_b64=b64url_encode(public_key_to_raw(host_pk)),
        )

        code_verifier = "test_verifier_string_with_sufficient_entropy_123456"
        code_challenge = b64url_encode(hashlib.sha256(code_verifier.encode("ascii")).digest())
        ds = self.idp.db.create_discovery_session(
            client_id="rp-1",
            redirect_uri="http://127.0.0.1:9999/cb",
            oidc_state="st1",
            oidc_nonce="nn1",
            code_challenge=code_challenge,
            code_challenge_method="S256",
            scope="openid profile",
        )

        # Create transaction directly for unit test
        now = int(time.time())
        tx_id = "tx_replay_1"
        chal_bytes = cbor.encode_challenge(
            {
                "protocol_version": 1,
                "message_type": "AUTH_CHALLENGE",
                "credential_id": cred["credential_id"],
                "transaction_id": tx_id,
                "nonce": os.urandom(32),
                "issuer": self.cfg.issuer,
                "rp_client_id": "rp-1",
                "issued_at": now,
                "expires_at": now + 60,
                "host_key_id": pairing["host_key_id"],
                "idp_signing_kid": self.idp.keys.active_challenge_kid,
            }
        )
        self.idp.db.create_auth_transaction(
            transaction_id=tx_id,
            client_id="rp-1",
            credential_id=cred["credential_id"],
            user_id=user["user_id"],
            host_key_id=pairing["host_key_id"],
            lae_key_id=lae["lae_key_id"],
            nonce_hash="h1",
            challenge_bytes_b64=b64url_encode(chal_bytes),
            idp_signing_kid=self.idp.keys.active_challenge_kid,
            issued_at=now,
            expires_at=now + 60,
            discovery_session_id=ds["discovery_session_id"],
        )

        sig = sign_p256_raw(dev_sk, chal_bytes)
        msg = {
            "payload": {
                "transaction_id": tx_id,
                "credential_id": cred["credential_id"],
                "device_signature": b64url_encode(sig),
                "monotonic_counter": 1,
                "result_code": "OK",
            }
        }
        res1 = self.idp.verifier.verify_auth_response(msg)
        self.assertEqual(res1["status"], "ok")
        auth_code = res1["auth_code"]

        # Replay same response -> MUST fail
        res2 = self.idp.verifier.verify_auth_response(msg)
        self.assertEqual(res2["status"], "failed")

        # Token exchange with wrong PKCE verifier -> MUST fail, and code is single-use
        bad_tok = requests.post(
            f"{self.cfg.issuer}/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:9999/cb",
                "client_id": "rp-1",
                "code_verifier": "wrong_verifier",
            },
            timeout=5,
        )
        self.assertEqual(bad_tok.status_code, 400)

        # Even valid verifier after failed consumption fails (code single-use!)
        reused_tok = requests.post(
            f"{self.cfg.issuer}/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:9999/cb",
                "client_id": "rp-1",
                "code_verifier": code_verifier,
            },
            timeout=5,
        )
        self.assertEqual(reused_tok.status_code, 400)

        # Key rotation preserves overlap key in registry
        old_kid = self.idp.keys.active_challenge_kid
        new_kid = self.idp.keys.rotate_challenge_key()
        self.assertNotEqual(old_kid, new_kid)
        all_keys = self.idp.keys.get_challenge_public_keys()
        self.assertEqual(all_keys[old_kid]["status"], "overlap")
        self.assertEqual(all_keys[new_kid]["status"], "active")

        # Audit log redacts secrets
        self.idp.db.log_audit("TEST_EVENT", "admin", "ok", details={"raw_sram": "ABCD", "safe": 1})
        events = self.idp.db.list_audit_events(10)
        ev = next(e for e in events if e["event_type"] == "TEST_EVENT")
        self.assertIn("[REDACTED]", ev["details_json"])
        self.assertNotIn("ABCD", ev["details_json"])

        # Malformed audit limit returns 400 rather than 500
        bad_audit = requests.get(f"{self.cfg.issuer}/api/audit?limit=notanint", timeout=5)
        self.assertEqual(bad_audit.status_code, 400)

        # Protocol log redaction + /logs endpoint + limit validation
        self.idp.db.log_protocol_event(
            stage="auth_challenge",
            layer="crypto",
            source_component="IDP Server",
            target_component="Local Authenticator",
            channel="WSS",
            message_type="TEST_PROTO",
            summary="redaction check",
            trace_id="ds_redact_1",
            payload={"raw_sram": "SECRET_SRAM", "sk_host": "SECRET_KEY", "safe_field": "ok"},
        )
        pl_res = requests.get(f"{self.cfg.issuer}/api/logs?trace_id=ds_redact_1", timeout=5)
        self.assertEqual(pl_res.status_code, 200)
        pl_ev = next(e for e in pl_res.json()["events"] if e["message_type"] == "TEST_PROTO")
        self.assertEqual(pl_ev["payload"]["raw_sram"], "[REDACTED]")
        self.assertEqual(pl_ev["payload"]["sk_host"], "[REDACTED]")
        self.assertEqual(pl_ev["payload"]["safe_field"], "ok")
        bad_logs = requests.get(f"{self.cfg.issuer}/api/logs?limit=notanint", timeout=5)
        self.assertEqual(bad_logs.status_code, 400)
        self.assertEqual(requests.get(f"{self.cfg.issuer}/logs", timeout=5).status_code, 200)

        # Enrollment & pairing HTTP endpoints MUST reject requests without proof-of-possession
        no_pop_enroll = requests.post(
            f"{self.cfg.issuer}/api/credentials/enroll",
            json={
                "user_id": user["user_id"],
                "device_public_key": b64url_encode(public_key_to_raw(dev_pk)),
                "device_label": "No PoP Device",
            },
            timeout=5,
        )
        self.assertEqual(no_pop_enroll.status_code, 400)

        no_pop_pair = requests.post(
            f"{self.cfg.issuer}/api/pairings",
            json={
                "credential_id": cred["credential_id"],
                "lae_key_id": lae["lae_key_id"],
                "host_public_key": b64url_encode(public_key_to_raw(host_pk)),
            },
            timeout=5,
        )
        self.assertEqual(no_pop_pair.status_code, 400)

        # Cross-origin POST to admin/revoke endpoints MUST be blocked with 403
        csrf_res = requests.post(
            f"{self.cfg.issuer}/revoke",
            data={"credential_id": cred["credential_id"]},
            headers={"Origin": "https://evil.example"},
            timeout=5,
        )
        self.assertEqual(csrf_res.status_code, 403)

        # Missing monotonic_counter in AUTH_RESPONSE must be rejected
        tx2_id = "tx_missing_counter"
        chal2 = cbor.encode_challenge(
            {
                "protocol_version": 1,
                "message_type": "AUTH_CHALLENGE",
                "credential_id": cred["credential_id"],
                "transaction_id": tx2_id,
                "nonce": os.urandom(32),
                "issuer": self.cfg.issuer,
                "rp_client_id": "rp-1",
                "issued_at": now,
                "expires_at": now + 60,
                "host_key_id": pairing["host_key_id"],
                "idp_signing_kid": self.idp.keys.active_challenge_kid,
            }
        )
        self.idp.db.create_auth_transaction(
            transaction_id=tx2_id,
            client_id="rp-1",
            credential_id=cred["credential_id"],
            user_id=user["user_id"],
            host_key_id=pairing["host_key_id"],
            lae_key_id=lae["lae_key_id"],
            nonce_hash="h2",
            challenge_bytes_b64=b64url_encode(chal2),
            idp_signing_kid=self.idp.keys.active_challenge_kid,
            issued_at=now,
            expires_at=now + 60,
            discovery_session_id=ds["discovery_session_id"],
        )
        res_no_ctr = self.idp.verifier.verify_auth_response(
            {
                "payload": {
                    "transaction_id": tx2_id,
                    "credential_id": cred["credential_id"],
                    "device_signature": b64url_encode(sign_p256_raw(dev_sk, chal2)),
                    "result_code": "OK",
                }
            }
        )
        self.assertEqual(res_no_ctr["status"], "failed")
        self.assertEqual(res_no_ctr["reason"], "monotonic_counter_regression")

    def test_idp_restart_with_existing_keys_and_rotation(self):
        # Stop and create a fresh runtime against the same keys_dir/db_path (ensures *.pub.pem is skipped)
        rotated_kid = self.idp.keys.rotate_challenge_key(kid="idp-sig-v2")
        self.idp.stop()
        restarted = IDPServerRuntime(self.cfg)
        try:
            self.assertEqual(restarted.keys.active_challenge_kid, rotated_kid)
            keys = restarted.keys.get_challenge_public_keys()
            self.assertIn("idp-sig-v1", keys)
            self.assertIn("idp-sig-v2", keys)
        finally:
            restarted.stop()


if __name__ == "__main__":
    unittest.main()
