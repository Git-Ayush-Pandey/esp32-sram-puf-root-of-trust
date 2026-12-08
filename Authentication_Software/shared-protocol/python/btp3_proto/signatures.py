"""ECDSA P-256 (secp256r1 / ES256) signature, public key, and JWT helpers."""

from __future__ import annotations

import base64
import json
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)


class SignatureError(ValueError):
    """Raised on signature or key format validation failure."""


def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + pad)


def generate_p256_keypair() -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    sk = ec.generate_private_key(ec.SECP256R1())
    return sk, sk.public_key()


def private_key_from_scalar(scalar_bytes: bytes) -> ec.EllipticCurvePrivateKey:
    """Derive a P-256 private key from a 32-byte non-zero scalar modulo curve order."""
    if len(scalar_bytes) != 32:
        raise SignatureError("P-256 scalar must be 32 bytes")
    # Curve order n for NIST P-256
    n = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
    d = (int.from_bytes(scalar_bytes, "big") % (n - 1)) + 1
    return ec.derive_private_key(d, ec.SECP256R1())


def private_key_to_pem(sk: ec.EllipticCurvePrivateKey) -> bytes:
    return sk.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


def private_key_from_pem(pem_bytes: bytes) -> ec.EllipticCurvePrivateKey:
    key = serialization.load_pem_private_key(pem_bytes, password=None)
    if not isinstance(key, ec.EllipticCurvePrivateKey):
        raise SignatureError("Expected EC private key")
    return key


def public_key_to_raw(pk: ec.EllipticCurvePublicKey) -> bytes:
    """Return 65-byte uncompressed SEC1 point (0x04 || x || y)."""
    raw = pk.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    if len(raw) != 65 or raw[0] != 0x04:
        raise SignatureError("Unexpected uncompressed P-256 key length")
    return raw


def public_key_from_raw(raw: bytes) -> ec.EllipticCurvePublicKey:
    if len(raw) != 65 or raw[0] != 0x04:
        raise SignatureError("P-256 raw public key must be 65 bytes starting with 0x04")
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), raw)


def public_key_to_pem(pk: ec.EllipticCurvePublicKey) -> bytes:
    return pk.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )


def public_key_from_pem(pem_bytes: bytes) -> ec.EllipticCurvePublicKey:
    key = serialization.load_pem_public_key(pem_bytes)
    if not isinstance(key, ec.EllipticCurvePublicKey):
        raise SignatureError("Expected EC public key")
    return key


def sign_p256_raw(sk: ec.EllipticCurvePrivateKey, message: bytes) -> bytes:
    """Sign message with ECDSA P-256 / SHA-256 and return 64-byte raw (r || s)."""
    der_sig = sk.sign(message, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der_sig)
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def verify_p256_raw(pk: ec.EllipticCurvePublicKey, message: bytes, sig_raw: bytes) -> bool:
    """Verify a 64-byte raw (r || s) ECDSA P-256 / SHA-256 signature."""
    if len(sig_raw) != 64:
        return False
    r = int.from_bytes(sig_raw[:32], "big")
    s = int.from_bytes(sig_raw[32:], "big")
    if r == 0 or s == 0:
        return False
    try:
        der_sig = encode_dss_signature(r, s)
        pk.verify(der_sig, message, ec.ECDSA(hashes.SHA256()))
        return True
    except Exception:
        return False


def public_key_to_jwk(pk: ec.EllipticCurvePublicKey, kid: str) -> dict[str, str]:
    raw = public_key_to_raw(pk)
    return {
        "kty": "EC",
        "crv": "P-256",
        "alg": "ES256",
        "use": "sig",
        "kid": kid,
        "x": b64url_encode(raw[1:33]),
        "y": b64url_encode(raw[33:65]),
    }


def jwk_to_public_key(jwk: dict[str, Any]) -> ec.EllipticCurvePublicKey:
    if jwk.get("kty") != "EC" or jwk.get("crv") != "P-256":
        raise SignatureError("Unsupported JWK curve/type")
    x = b64url_decode(jwk["x"])
    y = b64url_decode(jwk["y"])
    if len(x) != 32 or len(y) != 32:
        raise SignatureError("Invalid JWK coordinate length")
    return public_key_from_raw(b"\x04" + x + y)


def sign_jwt_es256(claims: dict[str, Any], sk: ec.EllipticCurvePrivateKey, kid: str) -> str:
    header = {"alg": "ES256", "typ": "JWT", "kid": kid}
    h_b64 = b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    p_b64 = b64url_encode(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig_raw = sign_p256_raw(sk, signing_input)
    return f"{h_b64}.{p_b64}.{b64url_encode(sig_raw)}"


def verify_jwt_es256(token: str, jwks_by_kid: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    parts = token.split(".")
    if len(parts) != 3:
        raise SignatureError("Malformed JWT")
    h_b64, p_b64, s_b64 = parts
    try:
        header = json.loads(b64url_decode(h_b64))
        claims = json.loads(b64url_decode(p_b64))
        sig_raw = b64url_decode(s_b64)
    except Exception as exc:
        raise SignatureError("Invalid JWT encoding") from exc
    if header.get("alg") != "ES256":
        raise SignatureError("Unexpected JWT alg")
    kid = header.get("kid")
    if not kid or kid not in jwks_by_kid:
        raise SignatureError("Unknown JWT kid")
    pk = jwk_to_public_key(jwks_by_kid[kid])
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    if not verify_p256_raw(pk, signing_input, sig_raw):
        raise SignatureError("Invalid JWT signature")
    return header, claims


def build_ws_proof_message(
    server_nonce: str,
    credential_id: str,
    host_key_id: str,
    lae_key_id: str,
) -> bytes:
    """Domain-separated byte message for WSS DISCOVERY_PROOF (cannot collide with AUTH_CHALLENGE)."""
    return (
        f"BTP3-WS-PROOF-V1|{server_nonce}|{credential_id}|{host_key_id}|{lae_key_id}"
    ).encode("utf-8")
