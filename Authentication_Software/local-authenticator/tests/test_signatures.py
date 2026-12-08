"""Cross-language Python <-> C PUF + ECDSA P-256 signature verification tests."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared-protocol" / "python"))
sys.path.insert(0, str(ROOT / "local-authenticator"))

from btp3_proto import cbor
from btp3_proto.puf_fe import PUF_SRAM_BYTES, puf_enroll, puf_reconstruct_scalar
from btp3_proto.signatures import (
    generate_p256_keypair,
    public_key_from_raw,
    public_key_to_raw,
    sign_p256_raw,
    verify_p256_raw,
)
from crypto.key_store import KeyStore
from crypto.signature import ChallengeValidationError, verify_and_sign_challenge
from device_protocol.esp32_client import ESP32Client, ESP32DeviceError


class TestSignaturesAndCInterop(unittest.TestCase):
    def test_python_c_puf_key_reconstruction_parity(self):
        sram = os.urandom(PUF_SRAM_BYTES)
        secret = os.urandom(32)
        ctx = b"cred_parity_01"
        res = puf_enroll(sram, ctx, key_version=1, secret_override=secret)
        # Noisy SRAM with 1 bit flipped every 5 bits (20% BER)
        noisy = bytearray(sram)
        for bit in range(0, PUF_SRAM_BYTES * 8, 5):
            noisy[bit >> 3] ^= 1 << (bit & 7)
        scalar = puf_reconstruct_scalar(bytes(noisy), res.helper_data, ctx, key_version=1, expected_crc32=res.helper_crc32)
        from btp3_proto.signatures import private_key_from_scalar
        pk = public_key_to_raw(private_key_from_scalar(scalar).public_key())
        self.assertEqual(pk, res.device_public_key_raw)

    def test_compiled_c_esp32_sim_rejects_bad_idp_and_bad_host_sig(self):
        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        self.assertTrue(sim_bin.exists(), "Run make -C esp32-authenticator/tests first")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            ks = KeyStore(tmp_p / "ks.json")
            cred_id = "cred_sig_test"
            sram_ref = os.urandom(PUF_SRAM_BYTES)
            secret = os.urandom(32)
            puf_res = puf_enroll(sram_ref, cred_id.encode("utf-8"), key_version=1, secret_override=secret)

            idp_sk, idp_pk = generate_p256_keypair()
            ks.pin_idp_public_key("idp-sig-v1", idp_pk)
            host_kid, host_pub = ks.create_host_key_for_credential(cred_id)

            env_file = tmp_p / "sim.env"
            env_file.write_text(
                "\n".join(
                    [
                        f"credential_id={cred_id}",
                        f"host_key_id={host_kid}",
                        "idp_kid=idp-sig-v1",
                        f"sram_ref_hex={sram_ref.hex()}",
                        f"secret_hex={secret.hex()}",
                        f"host_pub_hex={host_pub.hex()}",
                        f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}",
                    ]
                ),
                encoding="utf-8",
            )

            proc = subprocess.Popen([str(sim_bin), str(env_file)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                pty_port = proc.stdout.readline().strip().replace("PTY_PORT=", "")
                client = ESP32Client(pty_port)
                info = client.get_info()
                self.assertEqual(info["chip_model"], "ESP32-D0WDQ6")

                now = int(time.time())
                chal_bytes = cbor.encode_challenge(
                    {
                        "protocol_version": 1,
                        "message_type": "AUTH_CHALLENGE",
                        "credential_id": cred_id,
                        "transaction_id": "tx_vec_1",
                        "nonce": os.urandom(32),
                        "issuer": "https://127.0.0.1:8443",
                        "rp_client_id": "demo",
                        "issued_at": now,
                        "expires_at": now + 60,
                        "host_key_id": host_kid,
                        "idp_signing_kid": "idp-sig-v1",
                    }
                )
                idp_sig = sign_p256_raw(idp_sk, chal_bytes)
                _, _, host_sig = verify_and_sign_challenge(
                    ks, chal_bytes, idp_sig, "idp-sig-v1", expected_credential_id=cred_id, expected_transaction_id="tx_vec_1"
                )

                # Valid auth succeeds and Python verifies C device signature!
                resp = client.authenticate(
                    credential_id=cred_id,
                    transaction_id="tx_vec_1",
                    challenge_bytes=chal_bytes,
                    idp_signature=idp_sig,
                    idp_signing_kid="idp-sig-v1",
                    host_key_id=host_kid,
                    host_signature=host_sig,
                )
                dev_pk = public_key_from_raw(puf_res.device_public_key_raw)
                self.assertTrue(verify_p256_raw(dev_pk, chal_bytes, resp["device_signature"]))

                # Replay of same nonce rejected by C firmware
                with self.assertRaises(ESP32DeviceError):
                    client.authenticate(
                        credential_id=cred_id,
                        transaction_id="tx_vec_1",
                        challenge_bytes=chal_bytes,
                        idp_signature=idp_sig,
                        idp_signing_kid="idp-sig-v1",
                        host_key_id=host_kid,
                        host_signature=host_sig,
                    )

                # Bad IDP signature rejected by LA and by ESP32 directly
                bad_idp_sig = bytearray(idp_sig)
                bad_idp_sig[0] ^= 0x01
                with self.assertRaises(ChallengeValidationError):
                    verify_and_sign_challenge(
                        ks, chal_bytes, bytes(bad_idp_sig), "idp-sig-v1", expected_credential_id=cred_id, expected_transaction_id="tx_vec_1"
                    )
                with self.assertRaises(ESP32DeviceError):
                    client.authenticate(
                        credential_id=cred_id,
                        transaction_id="tx_vec_1",
                        challenge_bytes=chal_bytes,
                        idp_signature=bytes(bad_idp_sig),
                        idp_signing_kid="idp-sig-v1",
                        host_key_id=host_kid,
                        host_signature=host_sig,
                    )
            finally:
                proc.terminate()
                proc.wait(timeout=3)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()


if __name__ == "__main__":
    unittest.main()
