"""HPKE RFC 9180 Appendix A.1.1 official test vector and tamper tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared-protocol" / "python"))

from btp3_proto import hpke


class TestHPKERFC9180(unittest.TestCase):
    def test_rfc9180_appendix_a1_1_base_vector(self):
        # Official RFC 9180 Appendix A.1.1 vector:
        # DHKEM(X25519, HKDF-SHA256), HKDF-SHA256, AES-128-GCM, mode=0x00 (Base)
        ikm_e = bytes.fromhex("7268600d403fce431561aef583ee1613527cff655c1343f29812e66706df3234")
        ikm_r = bytes.fromhex("6db9df30aa07dd42ee5e8181afdb977e538f5e1fec8a06223f33f7013e525037")
        info = bytes.fromhex("4f6465206f6e2061204772656369616e2055726e")
        aad = bytes.fromhex("436f756e742d30")
        pt = bytes.fromhex("4265617574792069732074727574682c20747275746820626561757479")

        expected_pk_rm = bytes.fromhex("3948cfe0ad1ddb695d780e59077195da6c56506b027329794ab02bca80815c4d")
        expected_enc = bytes.fromhex("37fda3567bdbd628e88668c3c8d7e97d1d1253b6d4ea6d44c150f741f1bf4431")
        expected_ct = bytes.fromhex(
            "f938558b5d72f1a23810b4be2ab4f84331acc02fc97babc53a52ae8218a355a96d8770ac83d07bea87e13c512a"
        )

        sk_e, _ = hpke.derive_keypair(ikm_e)
        sk_r, pk_r = hpke.derive_keypair(ikm_r)
        self.assertEqual(pk_r, expected_pk_rm)

        sealed = hpke.seal_base(pk_r, info, aad, pt, eph_sk_override=sk_e)
        self.assertEqual(sealed.enc, expected_enc)
        self.assertEqual(sealed.ciphertext, expected_ct)

        opened = hpke.open_base(sealed.enc, sk_r, info, aad, sealed.ciphertext)
        self.assertEqual(opened, pt)

    def test_wrong_recipient_or_aad_or_tamper_fails(self):
        sk_r1, pk_r1 = hpke.generate_x25519_keypair()
        sk_r2, _ = hpke.generate_x25519_keypair()
        sealed = hpke.seal_base(pk_r1, b"info", b"aad-1", b"secret-challenge")

        with self.assertRaises(hpke.HPKEError):
            hpke.open_base(sealed.enc, sk_r2, b"info", b"aad-1", sealed.ciphertext)
        with self.assertRaises(hpke.HPKEError):
            hpke.open_base(sealed.enc, sk_r1, b"info", b"aad-2", sealed.ciphertext)
        bad_ct = bytearray(sealed.ciphertext)
        bad_ct[0] ^= 0x01
        with self.assertRaises(hpke.HPKEError):
            hpke.open_base(sealed.enc, sk_r1, b"info", b"aad-1", bytes(bad_ct))


if __name__ == "__main__":
    unittest.main()
