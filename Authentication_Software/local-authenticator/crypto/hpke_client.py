"""HPKE decryption of IDP challenge packages using SK_LAE."""

from __future__ import annotations

from dataclasses import dataclass

from btp3_proto import cbor, hpke
from btp3_proto.signatures import b64url_decode
from crypto.key_store import KeyStore


@dataclass(frozen=True)
class OpenedChallengePackage:
    challenge_bytes: bytes
    idp_signature: bytes
    idp_signing_kid: str


def open_challenge_package(keystore: KeyStore, pkg: dict) -> OpenedChallengePackage:
    lae_key_id = pkg.get("lae_key_id")
    if lae_key_id != keystore.get_lae_key_id():
        raise hpke.HPKEError("Package addressed to a different LAE_Key_ID")

    cred_id = pkg["credential_id"]
    tx_id = pkg["transaction_id"]
    enc = b64url_decode(pkg["enc"])
    ct = b64url_decode(pkg["ciphertext"])

    sk_lae = keystore.get_lae_private_key()
    info = f"BTP3-LAE-HPKE-V1|{lae_key_id}".encode("utf-8")
    aad = f"{cred_id}|{tx_id}".encode("utf-8")

    plaintext = hpke.open_base(enc, sk_lae, info, aad, ct)
    decoded = cbor.loads(plaintext)
    if not isinstance(decoded, dict) or set(decoded.keys()) != {1, 2, 3}:
        raise hpke.HPKEError("Malformed inner signed challenge package")
    return OpenedChallengePackage(
        challenge_bytes=bytes(decoded[1]),
        idp_signature=bytes(decoded[2]),
        idp_signing_kid=str(decoded[3]),
    )
