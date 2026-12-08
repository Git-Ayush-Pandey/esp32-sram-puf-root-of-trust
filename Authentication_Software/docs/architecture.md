# BTP3 Architecture & Enrollment Notes

## Key Separation Summary

1. **IDP TLS Key (`idp.key`)**: Terminates TLS 1.3 for HTTPS & WSS (`wss://.../agent/v1`).
2. **IDP Challenge Signing Key (`idp_challenge_<kid>.pem`)**: Signs canonical CBOR `AUTH_CHALLENGE` bytes (`ECDSA-P256-SHA256`). Public key is pinned in ESP32 and Local Authenticator.
3. **IDP OIDC JWT Key (`idp_oidc_<kid>.pem`)**: Signs `ES256` OIDC ID tokens; public JWKs published at `/jwks.json`.
4. **LAE HPKE Key (`lae_key_id`)**: X25519 key pair used exclusively for RFC 9180 HPKE Base mode decryption of challenge envelopes.
5. **Host Pairing Key (`host_key_id`)**: Per-ESP32 ECDSA P-256 key pair proving authorized computer participation on `DISCOVERY_PROOF` and `AUTH_REQUEST`.
6. **ESP32 PUF Device Key**: Reconstructed transiently in RAM from BTP2-selected SRAM cells + helper data (`Gen`/`Rep` code-offset Hamming(7,4) + 5x repetition + HKDF-SHA256), zeroized immediately after signing.

## Security Boundaries

- **Discovery is untrusted**: `DISCOVER` returns an opaque `credential_id`; the browser UI only sees a per-session random `choice_id` and friendly display labels.
- **No inbound local listener**: Local Authenticator connects outbound over TLS 1.3 `wss://` (0-RTT disabled).
- **Atomic replay protection**: IDP consumes `auth_transactions` and `auth_codes` inside `BEGIN IMMEDIATE` transactions; ESP32 maintains an in-memory nonce ring buffer.
- **Fail-closed PUF**: If noisy SRAM exceeds ECC capacity or helper data CRC32 fails, reconstruction aborts and zeroizes transient buffers.
