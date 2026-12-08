"""Allowed ESP32 command definitions and deterministic CBOR payload encoders/decoders."""

from __future__ import annotations

from typing import Any

from btp3_proto import cbor
from btp3_proto.serial_frame import MsgType

ALLOWED_COMMANDS = {
    MsgType.GET_INFO_REQ,
    MsgType.DISCOVER_REQ,
    MsgType.PAIR_BEGIN_REQ,
    MsgType.PAIR_COMMIT_REQ,
    MsgType.AUTH_REQUEST,
    MsgType.GET_STATUS_REQ,
    MsgType.REVOKE_PAIRING_REQ,
    MsgType.ENROLL_REQ,
}


def encode_discover_req() -> bytes:
    return cbor.dumps({1: 1})


def encode_get_info_req() -> bytes:
    return cbor.dumps({1: 1})


def encode_get_status_req() -> bytes:
    return cbor.dumps({1: 1})


def encode_pair_begin_req(host_key_id: str) -> bytes:
    return cbor.dumps({1: host_key_id})


def encode_pair_commit_req(host_key_id: str, host_public_key_raw: bytes, idp_public_key_raw: bytes, idp_kid: str) -> bytes:
    return cbor.dumps(
        {
            1: host_key_id,
            2: host_public_key_raw,
            3: idp_public_key_raw,
            4: idp_kid,
        }
    )


def encode_revoke_pairing_req(host_key_id: str) -> bytes:
    return cbor.dumps({1: host_key_id})


def encode_enroll_req(credential_id: str, enrollment_nonce: str, force: bool = False) -> bytes:
    return cbor.dumps({1: credential_id, 2: enrollment_nonce, 3: bool(force)})


def encode_auth_request(
    *,
    credential_id: str,
    transaction_id: str,
    challenge_bytes: bytes,
    idp_signature: bytes,
    idp_signing_kid: str,
    host_key_id: str,
    host_signature: bytes,
) -> bytes:
    return cbor.dumps(
        {
            1: 1,
            2: credential_id,
            3: transaction_id,
            4: challenge_bytes,
            5: idp_signature,
            6: idp_signing_kid,
            7: host_key_id,
            8: host_signature,
        }
    )


def decode_cbor_response(payload: bytes) -> dict[Any, Any]:
    res = cbor.loads(payload)
    if not isinstance(res, dict):
        raise ValueError("ESP32 CBOR payload must be a map")
    return res
