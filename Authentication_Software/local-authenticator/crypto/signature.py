"""IDP signature verification, challenge field checks, and Host pairing signatures."""

from __future__ import annotations

import time
from typing import Any

from btp3_proto import cbor
from btp3_proto.signatures import build_ws_proof_message, verify_p256_raw, sign_p256_raw
from crypto.key_store import KeyStore


class ChallengeValidationError(ValueError):
    """Raised if IDP signature or challenge metadata validation fails."""


def verify_and_sign_challenge(
    keystore: KeyStore,
    challenge_bytes: bytes,
    idp_signature: bytes,
    idp_signing_kid: str,
    *,
    expected_credential_id: str,
    expected_transaction_id: str,
    expected_issuer: str | None = None,
) -> tuple[dict[str, Any], str, bytes]:
    """Verify IDP signature and challenge constraints, then sign challenge_bytes with SK_HOST."""
    try:
        idp_pk = keystore.get_idp_public_key(idp_signing_kid)
    except KeyError as exc:
        raise ChallengeValidationError(str(exc)) from exc

    if not verify_p256_raw(idp_pk, challenge_bytes, idp_signature):
        raise ChallengeValidationError("IDP signature verification failed")

    challenge = cbor.decode_challenge(challenge_bytes)
    if challenge["credential_id"] != expected_credential_id:
        raise ChallengeValidationError("credential_id mismatch")
    if challenge["transaction_id"] != expected_transaction_id:
        raise ChallengeValidationError("transaction_id mismatch")
    if challenge["idp_signing_kid"] != idp_signing_kid:
        raise ChallengeValidationError("idp_signing_kid mismatch")
    if expected_issuer and challenge["issuer"] != expected_issuer:
        raise ChallengeValidationError("issuer mismatch")

    now = int(time.time())
    if now > challenge["expires_at"]:
        raise ChallengeValidationError("Challenge already expired")

    host_key_id, sk_host = keystore.get_host_private_key(expected_credential_id)
    if challenge["host_key_id"] != host_key_id:
        raise ChallengeValidationError("host_key_id mismatch")

    host_sig = sign_p256_raw(sk_host, challenge_bytes)
    return challenge, host_key_id, host_sig


def sign_discovery_proof(
    keystore: KeyStore,
    *,
    server_nonce: str,
    credential_id: str,
    lae_key_id: str,
) -> tuple[str, bytes]:
    host_key_id, sk_host = keystore.get_host_private_key(credential_id)
    msg = build_ws_proof_message(server_nonce, credential_id, host_key_id, lae_key_id)
    return host_key_id, sign_p256_raw(sk_host, msg)


def sign_host_enrollment_proof(
    keystore: KeyStore,
    *,
    credential_id: str,
    enrollment_nonce: str,
) -> tuple[str, bytes, bytes]:
    from btp3_proto.signatures import public_key_to_raw

    host_key_id, sk_host = keystore.get_host_private_key(credential_id)
    msg = f"BTP3-REGISTER-HOST-V1|{enrollment_nonce}|{host_key_id}".encode("utf-8")
    return host_key_id, public_key_to_raw(sk_host.public_key()), sign_p256_raw(sk_host, msg)
