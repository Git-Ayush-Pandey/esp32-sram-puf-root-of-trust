# Authentication Software — SRAM-PUF Centralized Hardware Authentication System

Complete software implementation of the **SRAM-PUF-Based Centralized Hardware Authentication System** targeting **ESP32-D0WDQ6** with an **OpenID Connect (OIDC + PKCE)** Identity Provider, **TLS 1.3 + RFC 9180 HPKE** challenge delivery, **Chrome Manifest V3** extension + **Native Messaging**, **Local Authenticator** native application, **ESP32 C firmware**, and a host-compiled **ESP32 C hardware simulator** over a POSIX PTY.

## Repository Layout

- `shared-protocol/` — Frozen protocol spec (`protocol-version.md`), JSON schemas, and shared Python library (`btp3_proto`: deterministic CBOR, RFC 9180 HPKE Base mode, ECDSA P-256 / ES256 JWT, binary serial framing, pure-Python TLS 1.3 WebSocket server/client, and code-offset PUF fuzzy extractor).
- `idp-server/` — Centralized PUF Identity Provider (Flask OIDC + PKCE server, SQLite/PostgreSQL-compatible schema, `asyncio` TLS 1.3 WSS Agent Gateway, HPKE challenge sealing, atomic single-use transaction verification, key rotation, revocation, and secret-redacted audit logging).
- `idp-web/` — IDP login discovery UI (`/login`) and Registry/Audit Console (`/`).
- `demo-website/` — Participating Relying Party website (*Acme Research Portal*) implementing OIDC Authorization Code + PKCE with `Sign in with PUF`.
- `browser-extension/` — Chrome Manifest V3 extension (`externally_connectable` restricted to IDP origin only) + Native Messaging bridge + `popup/` UI + PNG icons.
- `local-authenticator/` — Native desktop authenticator (Chrome Native Messaging stdio host & daemon mode, USB-UART discovery, outbound `wss://` TLS 1.3 client, HPKE opener, OS Keychain/file keystore, host pairing signer, ESP32 serial client).
- `esp32-authenticator/` — ESP-IDF C firmware (`main/`, `puf/`, `crypto/`, `protocol/`, `pairing/`), host-compiled POSIX PTY simulator (`sim/esp32_sim.c`), and C unit tests (`tests/`).
- `scripts/` — Local TLS 1.3 PKI generator (`generate_certs_and_keys.py`), Chrome Native Messaging host installer (`install_native_host.py`), full stack runner (`run_demo.py`), and unified test runner (`run_integration_tests.py`).

## Quick Start

### 1. Build C Simulator & Run All Tests

```bash
.venv/bin/python scripts/run_integration_tests.py
```

### 2. Run the Full Local Demonstration Stack

```bash
.venv/bin/python scripts/run_demo.py
```

Then visit:
- Demo Relying Party: `https://127.0.0.1:8445` (click **Sign in with PUF**)
- PUF IDP Console & Audit Log: `https://127.0.0.1:8443`

*(Note: For local HTTPS development with self-signed CA `data/certs/ca.crt`, trust `data/certs/ca.crt` in your OS/browser or accept the local dev certificate warning.)*

### 3. Flashing Physical ESP32-D0WDQ6 Hardware

See `esp32-authenticator/` (`CMakeLists.txt`, `sdkconfig.defaults`, `partitions.csv`):

```bash
cd esp32-authenticator
idf.py set-target esp32
idf.py build flash monitor
```

> **Chip Revision Warning:** Verify each ESP32-D0WDQ6 unit's silicon revision (`espefuse.py summary` / `idf.py monitor`) before enabling Secure Boot. Revisions prior to v3.0 (such as v1.1) support Secure Boot V1; Secure Boot V2 requires revision v3.0+. Do not burn eFuses during development without a recovery plan.
