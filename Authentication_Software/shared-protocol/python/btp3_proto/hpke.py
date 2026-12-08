"""RFC 9180 Hybrid Public Key Encryption (HPKE) Base Mode:
DHKEM(X25519, HKDF-SHA256) + HKDF-SHA256 + AES-128-GCM.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEM_ID_X25519_SHA256 = 0x0020
KDF_ID_HKDF_SHA256 = 0x0001
AEAD_ID_AES_128_GCM = 0x0001
MODE_BASE = 0x00

N_SECRET = 32
N_ENC = 32
N_K = 16
N_N = 12
N_H = 32


class HPKEError(ValueError):
    """Raised when HPKE seal/open or key validation fails."""


def _i2osp(n: int, w: int) -> bytes:
    return n.to_bytes(w, "big")


def _hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    if not salt:
        salt = b"\x00" * N_H
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def _hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    out = bytearray()
    t = b""
    counter = 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha256).digest()
        out.extend(t)
        counter += 1
    return bytes(out[:length])


def _labeled_extract(suite_id: bytes, salt: bytes, label: bytes, ikm: bytes) -> bytes:
    labeled_ikm = b"HPKE-v1" + suite_id + label + ikm
    return _hkdf_extract(salt, labeled_ikm)


def _labeled_expand(suite_id: bytes, prk: bytes, label: bytes, info: bytes, length: int) -> bytes:
    labeled_info = _i2osp(length, 2) + b"HPKE-v1" + suite_id + label + info
    return _hkdf_expand(prk, labeled_info, length)


_KEM_SUITE_ID = b"KEM" + _i2osp(KEM_ID_X25519_SHA256, 2)
_HPKE_SUITE_ID = (
    b"HPKE"
    + _i2osp(KEM_ID_X25519_SHA256, 2)
    + _i2osp(KDF_ID_HKDF_SHA256, 2)
    + _i2osp(AEAD_ID_AES_128_GCM, 2)
)


def generate_x25519_keypair() -> tuple[bytes, bytes]:
    """Return (private_raw_32B, public_raw_32B) for X25519."""
    sk = x25519.X25519PrivateKey.generate()
    sk_bytes = sk.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pk_bytes = sk.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return sk_bytes, pk_bytes


def derive_keypair(ikm: bytes) -> tuple[bytes, bytes]:
    """RFC 9180 DeriveKeyPair for DHKEM(X25519, HKDF-SHA256) (deterministic for test vectors)."""
    dkp_prk = _labeled_extract(_KEM_SUITE_ID, b"", b"dkp_prk", ikm)
    sk_bytes = _labeled_expand(_KEM_SUITE_ID, dkp_prk, b"sk", b"", 32)
    sk = x25519.X25519PrivateKey.from_private_bytes(sk_bytes)
    pk_bytes = sk.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return sk_bytes, pk_bytes


def _extract_and_expand(dh: bytes, kem_context: bytes) -> bytes:
    eae_prk = _labeled_extract(_KEM_SUITE_ID, b"", b"eae_prk", dh)
    return _labeled_expand(_KEM_SUITE_ID, eae_prk, b"shared_secret", kem_context, N_SECRET)


def _dhkem_encap(pk_r_bytes: bytes, eph_sk_bytes: bytes | None = None) -> tuple[bytes, bytes]:
    if len(pk_r_bytes) != 32:
        raise HPKEError("Recipient X25519 public key must be 32 bytes")
    try:
        pk_r = x25519.X25519PublicKey.from_public_bytes(pk_r_bytes)
        if eph_sk_bytes is None:
            sk_e = x25519.X25519PrivateKey.generate()
        else:
            sk_e = x25519.X25519PrivateKey.from_private_bytes(eph_sk_bytes)
        enc = sk_e.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        dh = sk_e.exchange(pk_r)
    except Exception as exc:
        raise HPKEError(f"X25519 Encap failed: {exc}") from exc
    if dh == b"\x00" * 32:
        raise HPKEError("Invalid X25519 shared secret (all zeros)")
    kem_context = enc + pk_r_bytes
    shared_secret = _extract_and_expand(dh, kem_context)
    return shared_secret, enc


def _dhkem_decap(enc: bytes, sk_r_bytes: bytes) -> bytes:
    if len(enc) != 32 or len(sk_r_bytes) != 32:
        raise HPKEError("Invalid X25519 enc or secret key length")
    try:
        sk_r = x25519.X25519PrivateKey.from_private_bytes(sk_r_bytes)
        pk_e = x25519.X25519PublicKey.from_public_bytes(enc)
        pk_r_bytes = sk_r.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        dh = sk_r.exchange(pk_e)
    except Exception as exc:
        raise HPKEError(f"X25519 Decap failed: {exc}") from exc
    if dh == b"\x00" * 32:
        raise HPKEError("Invalid X25519 shared secret (all zeros)")
    kem_context = enc + pk_r_bytes
    return _extract_and_expand(dh, kem_context)


def _key_schedule(shared_secret: bytes, info: bytes) -> tuple[bytes, bytes]:
    psk_id_hash = _labeled_extract(_HPKE_SUITE_ID, b"", b"psk_id_hash", b"")
    info_hash = _labeled_extract(_HPKE_SUITE_ID, b"", b"info_hash", info)
    ks_context = bytes([MODE_BASE]) + psk_id_hash + info_hash

    secret = _labeled_extract(_HPKE_SUITE_ID, shared_secret, b"secret", b"")
    key = _labeled_expand(_HPKE_SUITE_ID, secret, b"key", ks_context, N_K)
    base_nonce = _labeled_expand(_HPKE_SUITE_ID, secret, b"base_nonce", ks_context, N_N)
    return key, base_nonce


def _compute_nonce(base_nonce: bytes, seq: int = 0) -> bytes:
    seq_bytes = _i2osp(seq, N_N)
    return bytes(a ^ b for a, b in zip(base_nonce, seq_bytes))


@dataclass(frozen=True)
class HPKECiphertext:
    enc: bytes
    ciphertext: bytes
    kem_id: int = KEM_ID_X25519_SHA256
    kdf_id: int = KDF_ID_HKDF_SHA256
    aead_id: int = AEAD_ID_AES_128_GCM


def seal_base(
    pk_r: bytes,
    info: bytes,
    aad: bytes,
    plaintext: bytes,
    *,
    eph_sk_override: bytes | None = None,
) -> HPKECiphertext:
    """RFC 9180 SealBase single-shot encryption."""
    shared_secret, enc = _dhkem_encap(pk_r, eph_sk_bytes=eph_sk_override)
    key, base_nonce = _key_schedule(shared_secret, info)
    nonce = _compute_nonce(base_nonce, seq=0)
    ct = AESGCM(key).encrypt(nonce, plaintext, aad)
    return HPKECiphertext(enc=enc, ciphertext=ct)


def open_base(
    enc: bytes,
    sk_r: bytes,
    info: bytes,
    aad: bytes,
    ciphertext: bytes,
) -> bytes:
    """RFC 9180 OpenBase single-shot decryption."""
    shared_secret = _dhkem_decap(enc, sk_r)
    key, base_nonce = _key_schedule(shared_secret, info)
    nonce = _compute_nonce(base_nonce, seq=0)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, aad)
    except Exception as exc:
        raise HPKEError("HPKE AEAD authentication/decryption failed") from exc
