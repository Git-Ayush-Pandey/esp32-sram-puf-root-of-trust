"""Serial framing, Native Messaging framing, and deterministic CBOR canonical tests."""

from __future__ import annotations

import io
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared-protocol" / "python"))
sys.path.insert(0, str(ROOT / "local-authenticator"))

from btp3_proto import cbor
from btp3_proto.serial_frame import MAX_PAYLOAD_LEN, FrameError, MsgType, decode_frame, encode_frame, read_frame_from_stream
from native_messaging.host_protocol import NativeMessagingError, read_native_message, write_native_message


class TestFramingAndCBOR(unittest.TestCase):
    def test_serial_frame_roundtrip_and_corruption(self):
        raw = encode_frame(MsgType.AUTH_REQUEST, 12345, b"\xa1\x01\x01")
        frame = decode_frame(raw)
        self.assertEqual(frame.msg_type, MsgType.AUTH_REQUEST)
        self.assertEqual(frame.request_id, 12345)
        self.assertEqual(frame.payload, b"\xa1\x01\x01")

        # Stream resync across consecutive 0x42 ('B') garbage bytes and boot text containing "BT" before valid magic
        noisy_stream = io.BytesIO(b"\x54\x42\x42BTP3 boot log...\r\n" + raw)
        synced = read_frame_from_stream(noisy_stream.read)
        self.assertEqual(synced.request_id, 12345)
        self.assertEqual(synced.payload, b"\xa1\x01\x01")

        corrupt = bytearray(raw)
        corrupt[-1] ^= 0x55
        with self.assertRaises(FrameError):
            decode_frame(bytes(corrupt))

        with self.assertRaises(FrameError):
            encode_frame(MsgType.DISCOVER_REQ, 1, b"x" * (MAX_PAYLOAD_LEN + 1))

    def test_native_messaging_roundtrip(self):
        buf = io.BytesIO()
        write_native_message({"type": "START_DISCOVERY", "protocol_version": 1, "discovery_session_id": "ds_1"}, buf)
        buf.seek(0)
        msg = read_native_message(buf)
        self.assertEqual(msg["discovery_session_id"], "ds_1")

        bad = io.BytesIO(b"\x00\x00\x00\x00")
        with self.assertRaises(NativeMessagingError):
            read_native_message(bad)

    def test_deterministic_cbor_challenge_canonical(self):
        ch = {
            "protocol_version": 1,
            "message_type": "AUTH_CHALLENGE",
            "credential_id": "cred_1",
            "transaction_id": "tx_1",
            "nonce": os.urandom(32),
            "issuer": "https://127.0.0.1:8443",
            "rp_client_id": "demo",
            "issued_at": 1700000000,
            "expires_at": 1700000120,
            "host_key_id": "host_1",
            "idp_signing_kid": "idp-sig-v1",
        }
        b1 = cbor.encode_challenge(ch)
        b2 = cbor.encode_challenge(dict(reversed(list(ch.items()))))
        self.assertEqual(b1, b2)
        decoded = cbor.decode_challenge(b1)
        self.assertEqual(decoded["nonce"], ch["nonce"])
        self.assertEqual(decoded["issuer"], ch["issuer"])

    def test_native_host_accepts_chrome_extension_origin_arg(self):
        import subprocess
        import tempfile

        buf = io.BytesIO()
        write_native_message({"type": "GET_AGENT_STATUS", "protocol_version": 1}, buf)
        main_py = ROOT / "local-authenticator" / "app" / "main.py"
        with tempfile.TemporaryDirectory() as tmp:
            ks_path = Path(tmp) / "ks.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(main_py),
                    "chrome-extension://abcdefghijklmnopabcdefghijklmnop/",
                    "--keystore",
                    str(ks_path),
                    "--wss-url",
                    "ws://127.0.0.1:1/agent/v1",
                    "--no-tls",
                ],
                input=buf.getvalue(),
                capture_output=True,
                timeout=10,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="replace"))
        resp = read_native_message(io.BytesIO(proc.stdout))
        self.assertIsNotNone(resp)
        self.assertEqual(resp["type"], "AGENT_STATUS")


if __name__ == "__main__":
    unittest.main()
