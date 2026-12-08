# BTP3 Protocol Specification (Version 1)

This document freezes the byte-level protocol decisions for BTP3 Milestone 0.

## 1. Cryptographic Suites

- **Device & Host & IDP Challenge Signatures**: `ECDSA-P256-SHA256` (`secp256r1` / NIST P-256 with SHA-256), encoded as fixed 64-byte raw `(r || s)` big-endian integers for serial/CBOR transport and 65-byte uncompressed `0x04 || x || y` for raw EC public keys.
- **OIDC ID Token Signatures**: `ES256` (ECDSA P-256 + SHA-256) JWS with JWK published at `/.well-known/openid-configuration` -> `/jwks.json`.
- **HPKE Envelope (LAE)**: RFC 9180 Base mode (`mode = 0x00`):
  - KEM: `DHKEM(X25519, HKDF-SHA256)` (`0x0020`)
  - KDF: `HKDF-SHA256` (`0x0001`)
  - AEAD: `AES-128-GCM` (`0x0001`)
- **Transport**: Outbound WebSocket (`wss://`) over TLS 1.3 (ephemeral ECDHE + AEAD, 0-RTT disabled).

## 2. Canonical Challenge (`challenge_bytes`)

Encoded using Deterministic CBOR (RFC 8949 Section 4.2) as a CBOR map with integer keys `1..11` in ascending order:

| Key | Name | CBOR Type | Notes |
|---|---|---|---|
| `1` | `protocol_version` | uint (`1`) | Fixed protocol version |
| `2` | `message_type` | tstr | `"AUTH_CHALLENGE"` |
| `3` | `credential_id` | tstr | Opaque random credential ID |
| `4` | `transaction_id` | tstr | Single-use transaction UUID |
| `5` | `nonce` | bstr | 32-byte CSPRNG nonce |
| `6` | `issuer` | tstr | IDP issuer URL |
| `7` | `rp_client_id` | tstr | Registered OIDC client ID |
| `8` | `issued_at` | uint | UTC epoch seconds |
| `9` | `expires_at` | uint | UTC epoch seconds |
| `10` | `host_key_id` | tstr | Authorized host pairing key ID |
| `11` | `idp_signing_kid` | tstr | IDP signing key ID |

All three challenge signatures (`S_IDP`, `S_HOST`, `S_DEVICE`) are computed over the **exact** `challenge_bytes` byte sequence using `ECDSA-P256-SHA256`.

## 3. Serial Framing (`Local Authenticator <-> ESP32`)

```
+--------+---------+----------+------------+-------------+---------+--------+
| Magic  | Version | MsgType  | RequestID  | PayloadLen  | Payload | CRC-32 |
| 2 B    | 1 B     | 1 B      | 4 B (BE)   | 2 B (BE)    | N B     | 4 B BE |
| 0x4254 | 0x01    | uint8    | uint32     | <= 2048     | CBOR    | IEEE   |
+--------+---------+----------+------------+-------------+---------+--------+
```

CRC-32 (IEEE 802.3, polynomial `0xEDB88320`) covers `Version || MsgType || RequestID || PayloadLen || Payload`.
CRC-32 is transport integrity detection only and does NOT provide authentication.

### Message Types

- `0x01` `GET_INFO_REQ` / `0x02` `GET_INFO_RESP`
- `0x03` `DISCOVER_REQ` / `0x04` `DISCOVER_RESP`
- `0x05` `PAIR_BEGIN_REQ` / `0x06` `PAIR_BEGIN_RESP`
- `0x07` `PAIR_COMMIT_REQ` / `0x08` `PAIR_COMMIT_RESP`
- `0x09` `AUTH_REQUEST` / `0x0A` `AUTH_RESPONSE`
- `0x0B` `GET_STATUS_REQ` / `0x0C` `GET_STATUS_RESP`
- `0x0D` `REVOKE_PAIRING_REQ` / `0x0E` `REVOKE_PAIRING_RESP`
- `0x7F` `ERROR_RESP`

## 4. PUF Fuzzy Extractor Parameters (Prototype BTP3 Baseline)

- **SRAM Window**: 280 bytes (2240 raw bits) captured from a 2 KiB reserved `.noinit` / dedicated DRAM region (`i * 7 mod 2048` offset selection) before runtime `.bss`/`.data` initialization.
- **ECC Construction**: Code-offset fuzzy extractor using 5-fold repetition + `(7,4)` Hamming syndrome (`64` nibbles × `7` Hamming codeword bits × `5` repetition copies = `2240` bits = `280` bytes -> 256-bit reproducible secret `R`, correcting bit errors reliably at 20%+ BER across PVT variations while verifying reconstructed public key match fail-closed).
- **Key Derivation**: `key_seed = HKDF-SHA256(ikm=R, salt=device_context, info="BTP3-PUF-P256-V1|" + key_version, len=32)` mapped via `(seed mod (n-1)) + 1` to NIST P-256 scalar `d in [1, n-1]`.
