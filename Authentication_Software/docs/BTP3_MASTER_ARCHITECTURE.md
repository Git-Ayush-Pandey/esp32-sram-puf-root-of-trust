# BTP3 — Master Architecture, Theory & Recreation Blueprint

> **Document Purpose:** This is the single-source-of-truth master specification for the **BTP3 SRAM-PUF Centralized Hardware Authentication System** (targeting **ESP32-D0WDQ6**). It covers the underlying theory, cryptographic design, wire-level protocols, C firmware internals, database schema, security boundaries, local/cloud service architecture, testing/simulation lab, and complete step-by-step instructions to recreate or extend the project from scratch.

---

## 1. Executive Overview & Problem Statement

### 1.1 Why Traditional Authentication Falls Short
1. **Password-based authentication** suffers from weak user secrets, credential stuffing, and phishing.
2. **Conventional hardware security keys** (e.g., standard FIDO2/U2F tokens) store their long-term ECDSA/EdDSA private keys in **non-volatile memory (NVM / Flash / EEPROM)**. Under physical chip-decapping, microprobing, or side-channel/flash-readout attacks, a stored static secret can be extracted and cloned.

### 1.2 The BTP3 Solution (Bridge from BTP2 to BTP3)
- **BTP2** characterized the physical **SRAM power-up state** of **ESP32-D0WDQ6** microcontrollers—proving uniqueness across chips, stability across power cycles, and optimal cell selection.
- **BTP3** turns that noisy physical silicon fingerprint into a **full, standards-compliant OpenID Connect (OIDC + PKCE) Identity Provider (IdP)** and hardware authenticator ecosystem:
  - **Zero Stored Private Keys:** The ESP32 never stores its device private key in Flash/NVS. Instead, it transiently reconstructs the ECDSA P-256 private scalar in RAM from SRAM power-up noise + public helper data, signs the challenge, and immediately zeroizes RAM.
  - **Centralized Single Sign-On (SSO):** Any standard OIDC Relying Party (RP) website integrates via **"Sign in with PUF"** without custom hardware drivers.
  - **Three-Layer Trust (`S_IDP` + `S_HOST` + `S_DEVICE`):** Authentication requires cryptographic proof from the central IDP, an explicitly paired workstation (Local Authenticator), and the physical ESP32 hardware.
  - **Zero Inbound Local Ports:** The Local Authenticator never opens a local listening HTTP/WebSocket port; it communicates with the browser via Chrome Native Messaging (`stdio`) and connects outbound to the IDP over TLS 1.3 `wss://`.

---

## 2. Theoretical Foundations

### 2.1 SRAM Physical Unclonable Functions (SRAM-PUF)
- An **SRAM cell** is a cross-coupled CMOS inverter pair (6-transistor latch). Due to microscopic, uncontrollable manufacturing variations (random dopant fluctuations, oxide thickness, threshold voltage mismatch), each cell has an intrinsic bias toward settling at `0` or `1` when powered on without prior initialization.
- This power-up pattern acts as a **silicon fingerprint** that is:
  - **Unique** per physical chip (inter-chip Hamming distance $\approx 50\%$).
  - **Unclonable** (cannot be duplicated even by the same foundry).
  - **Volatile** (disappears when power is removed; no secret exists at rest).
- **Noise Challenge:** Environmental changes (temperature, voltage ramp rate, aging) cause a fraction of SRAM bits (typically $5\%\text{–}20\%$) to flip between power cycles (intra-chip Bit Error Rate, BER).

### 2.2 Code-Offset Fuzzy Extractor (`Gen` & `Rep`)
To derive an exact, deterministic cryptographic key from noisy SRAM readings, BTP3 implements a **Code-Offset Fuzzy Extractor**:
- **Parameters (`esp32-authenticator/puf/puf.h` & `shared-protocol/python/btp3_proto/puf_fe.py`):**
  - Target secret $R$: **32 bytes = 256 bits = 64 nibbles** (`BTP3_PUF_SECRET_BYTES = 32`, `BTP3_PUF_NIBBLES = 64`).
  - Inner ECC: **Hamming(7,4)** (`BTP3_PUF_HAMMING_BITS = 7`) — encodes each 4-bit nibble into a 7-bit codeword, correcting any 1-bit error per 7-bit block.
  - Outer ECC: **5× Repetition Code** (`BTP3_PUF_REP_FACTOR = 5`) — repeats each bit 5 times and uses **5× Majority Vote** on decoding.
  - Total raw SRAM bits required:
    $$64\text{ nibbles} \times 7\text{ Hamming bits} \times 5\text{ copies} = 2240\text{ bits} = 280\text{ bytes}$$
    (`BTP3_PUF_SRAM_BYTES = 280`).
  - **Error Tolerance:** Tolerates **$>20\%$ raw bit noise** across power cycles and temperature/voltage variations.
- **Enrollment (`Gen`):**
  1. Generate a 256-bit CSPRNG secret $R$.
  2. Encode $R$ into a 2240-bit codeword $C = \text{Rep}_5(\text{Hamming}_{7,4}(R))$.
  3. Capture reference SRAM $S_{\text{ref}}$ (280 bytes).
  4. Compute public **Helper Data** $H = S_{\text{ref}} \oplus C$.
  5. Store $H$, $\text{CRC32}(H)$, and the expected public key $PK_{\text{dev}}$ in NVS. (Note: $H$ alone reveals zero usable secret without $S_{\text{ref}}$).
- **Reconstruction (`Rep`):**
  1. Capture noisy SRAM $S'$ (280 bytes).
  2. Verify $\text{CRC32}(H)$ (fail-closed if corrupted).
  3. Compute noisy codeword $C' = S' \oplus H$.
  4. Apply 5× majority voting per bit $\rightarrow$ 448 bits.
  5. Apply Hamming(7,4) syndrome decoding per 7-bit block $\rightarrow$ 64 nibbles = $R'$.
  6. Derive scalar $d$ via `HKDF-SHA256` and compute $PK' = d \cdot G$.
  7. **Fail-Closed Check:** Verify $PK' == PK_{\text{dev}}$. If mismatched (noise exceeded ECC capacity), abort signing and zeroize all buffers.

### 2.3 Key Derivation Function (`HKDF-SHA256` to `secp256r1`)
- The reconstructed 256-bit secret $R$ is mapped to a NIST P-256 (`secp256r1`) private scalar $d \in [1, n-1]$:
  $$\text{key\_seed} = \text{HKDF-SHA256}(\text{ikm}=R,\ \text{salt}=\text{device\_context},\ \text{info}=\texttt{"BTP3-PUF-P256-V1|"} \parallel \text{key\_version},\ L=32)$$
  $$d = (\text{int}(\text{key\_seed}) \bmod (n - 1)) + 1$$
  where $n$ is the order of the NIST P-256 curve.

### 2.4 Cryptographic Standards Used
| Standard / Primitive | Specification | Role in BTP3 |
|---|---|---|
| **ECDSA-P256-SHA256** | NIST P-256 (`secp256r1`), raw 64-byte `(r \|\| s)` | `S_IDP`, `S_HOST`, `S_DEVICE` signatures over canonical challenge bytes |
| **ES256 JWS** | ECDSA P-256 + SHA-256 JWT | Signs OIDC ID Tokens; public keys exposed at `/jwks.json` |
| **HPKE Base Mode** | RFC 9180 (`mode = 0x00`), `DHKEM(X25519, HKDF-SHA256)` (`0x0020`), `HKDF-SHA256` (`0x0001`), `AES-128-GCM` (`0x0001`) | End-to-end encryption of challenge packages from IDP to target Local Authenticator |
| **Deterministic CBOR** | RFC 8949 §4.2 | Canonical, ambiguity-free binary encoding of `AUTH_CHALLENGE` and serial payloads |
| **OIDC Core 1.0 + PKCE** | RFC 9700 (`code_challenge_method=S256`) | Federated login between Relying Parties and the PUF IDP |
| **TLS 1.3** | Ephemeral ECDHE + AEAD, **0-RTT disabled** | HTTPS (`8443`, `8445`) and outbound WebSocket `wss://` (`8444`) |

---

## 3. System Architecture (Five Decoupled, Trust-Isolated Components)

Authentication is split across five trust-isolated components so that compromising any single boundary cannot forge a login:

```mermaid
flowchart LR
    RP["05. Relying Party\n(demo-website :8445)\nOIDC + PKCE S256"] <-- "HTTPS / OIDC\n/authorize, /token" --> IDP["04. PUF IDP Server\n(idp-server :8443 / :8444)\nFlask + WSS + SQLite"]
    IDP <-- "Browser DOM\n(externally_connectable\nIDP origin only)" --> EXT["03. Browser Bridge\n(browser-extension)\nChrome MV3"]
    EXT <-- "Chrome Native Messaging\n(stdio pipes,\nzero local ports)" --> LA["02. Local Agent\n(local-authenticator)\nUSB/PTY + HPKE + S_HOST"]
    LA -- "Outbound TLS 1.3 WSS\nwss://127.0.0.1:8444/agent/v1\n(0-RTT disabled)" --> IDP
    LA <-- "USB-UART 115200 baud\nor POSIX PTY (0x4254 CBOR)" --> ESP["01. ESP32 Token\n(esp32-authenticator)\nSRAM-PUF + S_DEVICE"]
```

### Component Breakdown
1. **01 — ESP32 Token (`esp32-authenticator/`)**:
   - Hardware target: **ESP32-D0WDQ6** (`esp32dev`, 115200 baud USB-UART) or host-compiled **C Virtual Simulator (`sim/esp32_sim.c`)** over a POSIX PTY.
   - Captures `.noinit` SRAM startup state, reconstructs PUF key transiently in RAM, verifies `S_IDP` and `S_HOST`, checks monotonic counter & nonce ring buffer, signs `S_DEVICE`, and zeroizes RAM.
2. **02 — Local Agent / Local Authenticator (`local-authenticator/`)**:
   - Native desktop Python application running in Native Messaging stdio mode or daemon mode.
   - Scans USB-UART / PTY devices, decrypts RFC 9180 HPKE envelopes using its X25519 key (`lae_key_id`), verifies `S_IDP`, co-signs `S_HOST` using its per-device Host Pairing Key (`host_key_id`), and initiates an **outbound-only** TLS 1.3 `wss://` connection to the IDP.
3. **03 — Browser Bridge (`browser-extension/`)**:
   - Chrome **Manifest V3** extension (`manifest.json`, `service-worker.js`, `popup/`).
   - `externally_connectable` is strictly locked to `https://127.0.0.1:8443/*` and `https://localhost:8443/*` (IDP origins only).
   - Bridges IDP web UI discovery/login requests to the Local Authenticator over Chrome **Native Messaging** (`org.btp3.puf_authenticator`).
4. **04 — PUF IDP Server (`idp-server/` & `idp-web/`)**:
   - Flask HTTPS server (`:8443`) + `asyncio` TLS 1.3 WSS Agent Gateway (`:8444`) + SQLite database (`data/idp.sqlite3`).
   - Serves OIDC endpoints (`/.well-known/openid-configuration`, `/jwks.json`, `/authorize`, `/token`, `/userinfo`, `/revoke`), discovery UI (`/login`), Admin/Registry console (`/`), Registrations portal (`/registrations`), and protocol audit logs.
5. **05 — Relying Party (`demo-website/demo_rp.py`)**:
   - Sample OIDC client (*"Acme Research Portal"*, `:8445`) implementing **"Sign in with PUF"** using OIDC Authorization Code + PKCE (`S256`) and verifying `ES256` ID tokens against `/jwks.json`.

### Key Architectural Security Invariant: Zero Inbound Local Ports
- Unlike local helper daemons that bind `http://127.0.0.1:<port>` (exposing local endpoints to arbitrary untrusted browser tabs or CSRF/SSRF), the Local Authenticator **opens zero inbound listening sockets**.
- Browser communication uses Chrome Native Messaging (`stdio`), locked to the IDP origin.
- Server communication uses an **outbound** TLS 1.3 `wss://.../agent/v1` connection (with 0-RTT disabled).

---

## 4. Cryptographic Key Separation Model

BTP3 enforces strict key separation across 6 independent key identities:

| # | Key Identity | Algorithm | Storage Location | Purpose |
|---|---|---|---|---|
| 1 | **IDP TLS Key** (`idp.key` / `idp.crt`) | X.509 / TLS 1.3 | `data/certs/` | Terminates HTTPS (`:8443`) and WSS (`:8444`) |
| 2 | **IDP Challenge Signing Key** (`idp_challenge_<kid>.pem`) | ECDSA P-256 | Server PEM + Pinned in LA & ESP32 NVS (4 slots) | Signs canonical CBOR `AUTH_CHALLENGE` (`S_IDP`) |
| 3 | **IDP OIDC JWT Key** (`idp_oidc_<kid>.pem`) | ES256 (JWK) | Server PEM + `/jwks.json` | Signs OIDC ID Tokens |
| 4 | **LAE HPKE Key** (`lae_key_id`) | X25519 (RFC 9180) | OS Keychain / `data/la_keystore.json` | Decrypts HPKE challenge envelopes |
| 5 | **Host Pairing Key** (`host_key_id`) | ECDSA P-256 | Per-ESP32 on Host Keystore + Pinned in ESP32 NVS | Co-signs `DISCOVERY_PROOF` and `AUTH_REQUEST` (`S_HOST`) |
| 6 | **ESP32 PUF Device Key** (`SK_dev`, `PK_dev`) | ECDSA P-256 (Transient) | **RAM Only** (Zeroized immediately after signing); `PK_dev` in IDP DB & NVS | Signs hardware response (`S_DEVICE`) & enrollment proof |

---

## 5. On-Chip SRAM-PUF & C Firmware Internals (`esp32-authenticator/`)

### 5.1 Firmware Configuration (`main/firmware_config.h`)
- `BTP3_FIRMWARE_VERSION`: `"0.1.0"`
- `BTP3_CHIP_MODEL`: `"ESP32-D0WDQ6"`
- `BTP3_PROTOCOL_VERSION`: `1u`
- `BTP3_UART_BAUD`: `115200`
- `BTP3_NONCE_CACHE_SIZE`: `16` (in-memory ring buffer)
- `BTP3_PRODUCTION_BUILD`: `1` (raw SRAM / key extraction commands MUST remain disabled)

### 5.2 Key Reconstruction Pipeline (`puf/`)
1. **Pre-CRT0 Boot DRAM Capture (`btp3_puf_early_capture_init`):**
   - Reserves a **2 KiB `.noinit` DRAM region** so the C runtime (`crt0`) `.bss`/`.data` initialization does not zero out the power-up SRAM state.
   - Reads **280 bytes (2240 bits)** via strided offsets: `i * 7 mod 2048` (`selected_region.c`).
2. **Helper Data Load & CRC-32 Check (`helper_data.c`):**
   - Loads `btp3_puf_helper_record_t` from NVS (contains `version`, `key_version`, `helper_data[280]`, `helper_crc32`, `expected_device_pub65[65]`, `valid`).
   - Verifies `helper_crc32`. **Fail-closed:** Any mismatch aborts immediately.
3. **Fuzzy Extractor Reconstruction (`key_reconstruction.c`):**
   - XORs noisy SRAM with `helper_data`.
   - Applies **5× Majority Vote** across the 5 repetition copies $\rightarrow$ 448 bits.
   - Applies **Hamming(7,4)** decoding across 64 nibbles $\rightarrow$ 32-byte secret $R$.
   - Derives `dev_scalar[32]` using `HKDF-SHA256` mapped into $[1, n-1]$.
4. **Fail-Closed Public Key Verification:**
   - Computes $PK' = \text{dev\_scalar} \cdot G$ and compares against `expected_device_pub65`. Mismatch aborts signing.
5. **Signing & Volatile Zeroization (`crypto/secure_zeroize.c`):**
   - Signs `challenge_bytes` (`S_DEVICE`), increments the NVS **monotonic counter**, records the nonce in the 16-entry ring buffer, and wipes `sram_noisy` and `dev_scalar` via `btp3_secure_zeroize()` (compiler-barriered overwrite).

### 5.3 Host-Compiled C Virtual Simulator (`sim/esp32_sim.c`)
- Built from the **exact same C codebase** (`puf/`, `crypto/`, `protocol/`, `pairing/`, `main/auth_state_machine.c`) over a **POSIX PTY** (`--persist` NVS-like state file, configurable synthetic SRAM bit-flip noise masks via `btp3_puf_sim_set_noise_mask`, and batch fleet spawning for 1–10 virtual devices).

---

## 6. Wire-Level Protocols & Exact Message Schemas (`shared-protocol/`)

### 6.1 Binary Serial Framing (`Local Authenticator <-> ESP32`)
Defined in `shared-protocol/protocol-version.md` and `esp32-authenticator/protocol/serial_frame.h`:

```text
+--------+---------+----------+------------+-------------+---------+--------+
| Magic  | Version | MsgType  | RequestID  | PayloadLen  | Payload | CRC-32 |
| 2 B    | 1 B     | 1 B      | 4 B (BE)   | 2 B (BE)    | N B     | 4 B BE |
| 0x4254 | 0x01    | uint8    | uint32     | <= 2048     | CBOR    | IEEE   |
+--------+---------+----------+------------+-------------+---------+--------+
```

- **CRC-32:** IEEE 802.3 (`0xEDB88320`) covering `Version || MsgType || RequestID || PayloadLen || Payload` (transport integrity only; not cryptographic authentication).
- **Serial Message Types:**
  - `0x01` `GET_INFO_REQ` / `0x02` `GET_INFO_RESP`
  - `0x03` `DISCOVER_REQ` / `0x04` `DISCOVER_RESP`
  - `0x05` `PAIR_BEGIN_REQ` / `0x06` `PAIR_BEGIN_RESP`
  - `0x07` `PAIR_COMMIT_REQ` / `0x08` `PAIR_COMMIT_RESP`
  - `0x09` `AUTH_REQUEST` / `0x0A` `AUTH_RESPONSE`
  - `0x0B` `GET_STATUS_REQ` / `0x0C` `GET_STATUS_RESP`
  - `0x0D` `REVOKE_PAIRING_REQ` / `0x0E` `REVOKE_PAIRING_RESP`
  - `0x7F` `ERROR_RESP`

### 6.2 Canonical Challenge (`challenge_bytes` — Deterministic CBOR RFC 8949 §4.2)
Encoded as a CBOR map with integer keys `1..11` in ascending order:

| Key | Field Name | CBOR Type | Description |
|---|---|---|---|
| `1` | `protocol_version` | `uint` (`1`) | Fixed protocol version |
| `2` | `message_type` | `tstr` | `"AUTH_CHALLENGE"` |
| `3` | `credential_id` | `tstr` | Opaque random credential ID |
| `4` | `transaction_id` | `tstr` | Single-use transaction UUID |
| `5` | `nonce` | `bstr` | 32-byte CSPRNG nonce |
| `6` | `issuer` | `tstr` | IDP issuer URL |
| `7` | `rp_client_id` | `tstr` | Registered OIDC client ID |
| `8` | `issued_at` | `uint` | UTC epoch seconds |
| `9` | `expires_at` | `uint` | UTC epoch seconds (default TTL: 120s) |
| `10` | `host_key_id` | `tstr` | Authorized host pairing key ID |
| `11` | `idp_signing_kid` | `tstr` | IDP challenge signing key ID |

All three signatures (`S_IDP`, `S_HOST`, `S_DEVICE`) are computed over this **exact byte sequence**.

### 6.3 WebSocket Agent Envelope (`shared-protocol/schemas/ws_message.schema.json`)
JSON envelope over TLS 1.3 `wss://127.0.0.1:8444/agent/v1` with required fields: `protocol_version` (`1`), `message_type`, `message_id`, `payload`, plus optional `transaction_id`, `issued_at`.
Supported `message_type` values:
`AGENT_CONNECT`, `AGENT_STATUS`, `START_DISCOVERY`, `DISCOVERY_REPORT`, `DISCOVERY_PROOF_CHALLENGE`, `DISCOVERY_PROOF`, `ENROLL_USB_DEVICE`, `ENROLL_USB_RESULT`, `SYNC_IDP_KEY`, `SYNC_IDP_KEY_RESULT`, `AUTH_CHALLENGE_PACKAGE`, `AUTH_RESPONSE`, `AUTH_RESULT`, `TRACE_EVENTS`, `AGENT_DISCONNECT`, `ERROR`.

### 6.4 RFC 9180 HPKE Envelope
- **Mode:** Base (`0x00`), `DHKEM(X25519)` + `HKDF-SHA256` + `AES-128-GCM`.
- **Domain Info:** `"BTP3-LAE-HPKE-V1|" + lae_key_id`
- **Context AAD:** `credential_id + "|" + transaction_id` (binds ciphertext to target device and session).
- **Inner CBOR Plaintext:** `{1: challenge_bytes, 2: idp_sig, 3: idp_signing_kid}`.

---

## 7. End-to-End Protocol Flows

### 7.1 Device Enrollment, Host Pairing & Identity Lock
1. **Enrollment Nonce:** IDP issues a fresh `enrollment_nonce`.
2. **PUF Enrollment (`Gen`):** ESP32 captures SRAM, generates helper data $H$, transiently derives $PK_{\text{dev}}$, and signs `BTP3-ENROLL-DEVICE-V1` proof-of-possession.
3. **Host Pairing:** Local Authenticator generates $(SK_{\text{host}}, PK_{\text{host}})$ and commits $PK_{\text{host}}$ + pinned IDP key (`kid`) to ESP32 NVS via `PAIR_BEGIN_REQ` / `PAIR_COMMIT_REQ`.
4. **IDP Verification & Identity Lock:** IDP verifies both proofs before activating the credential. Once active, the ESP32's owner name and identity are **locked**—re-enrollment or cache edits attempting to rename an active ESP32 are rejected with **HTTP 409 (`registered_device_locked`)** until explicitly deleted/revoked via `/registrations`.

### 7.2 End-to-End Authentication Flow
1. **OIDC + PKCE Start:** RP (`:8445`) generates `code_verifier`, `code_challenge = S256(code_verifier)`, `state`, `nonce`, and redirects browser to IDP `/authorize`.
2. **Untrusted Discovery:** IDP `/login` triggers discovery via Chrome MV3 Extension $\rightarrow$ Native Messaging $\rightarrow$ Local Authenticator $\rightarrow$ USB/PTY `DISCOVER_REQ`. LA returns `DISCOVERY_PROOF` over `wss://`; IDP sanitizes choices (`sanitize_choices()`) so browser UI only sees a per-session random `choice_id` (`ch_...`) and friendly label.
3. **HPKE Challenge Creation:** User selects a device; IDP builds 11-field Deterministic CBOR `AUTH_CHALLENGE`, signs `S_IDP`, seals into HPKE envelope for `PK_LAE`, and sends `AUTH_CHALLENGE_PACKAGE` over `wss://`.
4. **Host Unseal & Co-Sign:** Local Authenticator decrypts HPKE, verifies `S_IDP`, appends `S_HOST` (`AUTH_REQUEST`), and sends binary serial frame (`0x4254`) to ESP32.
5. **ESP32 Execution:** Firmware verifies `S_IDP`, `S_HOST`, field bindings (`issuer`, `expires_at`, `host_key_id`), and 16-entry nonce ring buffer; reconstructs PUF key in RAM; signs `S_DEVICE`; increments monotonic counter; zeroizes RAM; returns `AUTH_RESPONSE`.
6. **Atomic Verification & OIDC Token Exchange:** IDP verifies `S_DEVICE` and `counter > last_counter`, atomically consumes `auth_transactions` (`BEGIN IMMEDIATE`), mints single-use `auth_code`, and redirects to RP. RP exchanges `auth_code` + `code_verifier` at `/token` and receives an `ES256` ID Token (`"amr": ["hwk", "puf"]`).

### 7.3 Live IDP Signing Key Rotation
- IDP manages independent key rings for `challenge_sig` and `oidc_jwt` (`active` $\rightarrow$ `overlap` $\rightarrow$ `revoked` in SQLite).
- Manual or timed auto-rotation (`30s`, `2m`, `5m`) pushes `SYNC_IDP_KEY` over `wss://` to Local Authenticator, which updates ESP32 NVS pinned key slots (up to 4 slots with oldest-slot eviction) via `PAIR_COMMIT`.

---

## 8. Database Schema (`idp-server/database/schema.sql`)

SQLite (`data/idp.sqlite3`, PostgreSQL-compatible, `PRAGMA foreign_keys = ON`):
1. `users`: `user_id`, `display_name`, `email`, `status` (`active|suspended|deleted`), `created_at`.
2. `credentials`: `credential_id`, `user_id`, `device_public_key`, `signature_algorithm`, `device_label`, `firmware_version`, `status` (`active|revoked|suspended`), `last_counter`, `created_at`.
3. `authenticator_instances`: `lae_key_id`, `lae_public_key`, `label`, `key_status` (`active|rotated|revoked`), `created_at`.
4. `host_pairings`: `host_key_id`, `credential_id`, `lae_key_id`, `host_public_key`, `status` (`active|revoked`), `paired_at`, `last_used_at`.
5. `oidc_clients`: `client_id`, `client_name`, `redirect_uris_json`, `allowed_scopes`, `status`.
6. `discovery_sessions`: `discovery_session_id`, `client_id`, `redirect_uri`, `oidc_state`, `oidc_nonce`, `code_challenge`, `code_challenge_method`, `scope`, `agent_session_id`, `choices_json`, `status`, `selected_transaction_id`, `auth_code`, `expires_at`.
7. `auth_transactions`: `transaction_id`, `client_id`, `credential_id`, `user_id`, `host_key_id`, `lae_key_id`, `nonce_hash` (UNIQUE), `challenge_bytes_b64`, `idp_signing_kid`, `status` (`pending|successful|failed|expired|consumed`), `expires_at`.
8. `auth_codes`: `code`, `transaction_id`, `client_id`, `user_id`, `redirect_uri`, `code_challenge`, `code_challenge_method`, `nonce`, `scope`, `expires_at`, `consumed`.
9. `access_tokens`: `token_hash`, `user_id`, `client_id`, `scope`, `expires_at`, `revoked`.
10. `idp_signing_keys`: `kid`, `purpose` (`challenge_sig|oidc_jwt`), `public_key_pem`, `status` (`active|overlap|revoked`), `created_at`.
11. `audit_events`: `event_id`, `event_type`, `actor_type`, `actor_id`, `target_id`, `outcome`, `details_json`, `created_at`.
12. `device_cache`: `cache_id`, `owner_name`, `device_number`, `credential_id` (UNIQUE), `puf_fingerprint`, `transport` (`usb|virtual`), `chip_model`, `port`, `usb_serial`, `sim_env_path`, `status` (`active|revoked|cached`).
13. `system_state`: `state_key`, `state_json`, `updated_at` (survives Exit $\rightarrow$ Restart cycles).
14. `protocol_logs`: `seq`, `log_id`, `trace_id`, `discovery_session_id`, `transaction_id`, `credential_id`, `stage`, `layer`, `source_component`, `target_component`, `channel`, `message_type`, `outcome`, `duration_ms`, `summary`, `payload_json`, `timestamp_iso`, `created_at_ns`.

---

## 9. Security Boundaries & Threat Model Matrix

| Threat Vector | Protection Mechanism | Enforcement Point |
|---|---|---|
| **Replay Attacks** | Single-use TX claim + 16-entry Nonce ring buffer | SQLite `BEGIN IMMEDIATE` + ESP32 RAM |
| **Cloned / Rolled Flash** | Strict `counter > last_counter` monotonic check | IDP Verification Service + ESP32 NVS |
| **Rogue Workstation** | Mandatory dual signatures (`S_IDP`, `S_HOST`) | Verified inside ESP32 firmware |
| **Untrusted Discovery UI** | Per-session opaque `choice_id` | `sanitize_choices()` in IDP |
| **PKCE / Code Interception** | Exact `redirect_uri` + `S256` `hmac.compare_digest` | IDP `/authorize` & `/token` |
| **Compromised Host / Key** | Instant credential/pairing/LAE revocation | Evicts live `wss://` bindings |
| **Local Port Scanning / CSRF** | Zero inbound local ports + `Origin` check | Chrome Native Messaging + Flask `before_request` |
| **Physical Flash Readout** | Zero stored device private key; transient RAM + zeroize | `btp3_puf_reconstruct_scalar` + `btp3_secure_zeroize` |

---

## 10. Complete Repository Blueprint & Recreation Guide

### 10.1 Directory Layout
- `shared-protocol/` — `protocol-version.md`, `schemas/ws_message.schema.json`, `python/btp3_proto/` (`cbor.py`, `hpke.py`, `puf_fe.py`, `serial_frame.py`, `signatures.py`, `trace.py`, `ws_transport.py`).
- `idp-server/` — `app/` (`server.py`, `config.py`, `key_manager.py`), `oidc/routes.py`, `credentials/routes.py`, `challenge_service/service.py`, `verification/service.py`, `discovery/service.py`, `database/` (`db.py`, `schema.sql`), `tests/test_idp_and_security.py`.
- `idp-web/` — `templates/` (`login.html`, `admin.html`, `registrations.html`, `_head.html`, `_header.html`) & `static/` JS/CSS.
- `demo-website/` — `demo_rp.py` (Acme Research Portal on `:8445`).
- `browser-extension/` — `manifest.json`, `service-worker.js`, `popup/`, `icons/`, `native_host/org.btp3.puf_authenticator.json.template`.
- `local-authenticator/` — `app/main.py`, `la_config.py`, `crypto/` (`hpke_client.py`, `signature.py`, `key_store.py`), `device_protocol/` (`esp32_client.py`, `framing.py`, `commands.py`), `discovery/` (`serial_enumerator.py`, `esp32_probe.py`, `registry_cache.py`), `idp_client/` (`websocket_client.py`, `oidc_session.py`), `native_messaging/`, `tests/`.
- `esp32-authenticator/` — `main/` (`app_main.c`, `auth_state_machine.c`, `firmware_config.h`), `puf/` (`selected_region.c`, `helper_data.c`, `key_reconstruction.c`, `puf_capture.c`), `crypto/` (`p256_portable.c`, `device_sign.c`, `idp_signature_verify.c`, `host_signature_verify.c`, `secure_zeroize.c`), `protocol/` (`serial_frame.c`, `cbor_min.c`, `command_parser.c`, `message_schema.c`), `pairing/` (`pairing_state.c`, `host_key_registry.c`), `sim/esp32_sim.c`, `tests/`.
- `scripts/` — `generate_certs_and_keys.py`, `install_native_host.py`, `virtual_manager.py`, `run_demo.py`, `run_integration_tests.py`.
- `docs/` — `architecture.md`, `btp3_presentation.tex`, `btp3_presentation.pdf`, `BTP3_MASTER_ARCHITECTURE.md`.

### 10.2 Environment Setup & Dependencies
1. **Python 3.10+** (tested on `3.14.3`):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install flask cryptography requests pyserial
   ```
2. **Default Ports & Environment Variables (`idp-server/app/config.py`):**
   - `BTP3_IDP_HOST` = `127.0.0.1`
   - `BTP3_IDP_PORT` = `8443` (HTTPS IDP + Web UI)
   - `BTP3_IDP_WSS_PORT` = `8444` (TLS 1.3 WSS Agent Gateway)
   - Demo Relying Party = `8445` (`https://127.0.0.1:8445`)
   - `BTP3_USE_TLS` = `1`
   - `BTP3_IDP_DB` = `data/idp.sqlite3`
   - `BTP3_KEYS_DIR` = `data/keys`
   - `BTP3_CERTS_DIR` = `data/certs`
3. **Generate Local PKI & Keys (if recreating from scratch):**
   ```bash
   .venv/bin/python scripts/generate_certs_and_keys.py
   ```
   *(Trust `data/certs/ca.crt` in your OS/browser for local HTTPS without warnings.)*
4. **Install Chrome Native Messaging Host & Load Extension:**
   - Load `browser-extension/` as an unpacked extension in `chrome://extensions` (Developer Mode).
   - Register the Native Messaging manifest via `scripts/install_native_host.py`.

### 10.3 Build & Run Verification Suite
```bash
.venv/bin/python scripts/run_integration_tests.py
```
Runs 3 stages:
1. **ESP32 C Unit Tests** (`make -C esp32-authenticator/tests test`) — CBOR schema, framing, crypto vectors, PUF ECC (`3 / 3 PASS`).
2. **IDP Server & Security Tests** (`idp-server/tests`) — OIDC PKCE, replay, expiry, revocation, rotation (`3 / 3 OK`).
3. **Local Authenticator & End-to-End Suite** (`local-authenticator/tests`) — HPKE RFC 9180, multi-ESP32 SSO, identity locks, restarts using `esp32_sim` (`21 / 21 OK`).

### 10.4 Run Full Local Demonstration Stack
```bash
.venv/bin/python scripts/run_demo.py
```
- Demo Relying Party: `https://127.0.0.1:8445` (click **Sign in with PUF**)
- PUF IDP Console & Audit Log: `https://127.0.0.1:8443`
- Registrations Directory: `https://127.0.0.1:8443/registrations`

### 10.5 Flashing Physical ESP32-D0WDQ6 Hardware
```bash
cd esp32-authenticator
idf.py set-target esp32
idf.py build flash monitor
```
> **Silicon Revision Warning:** Verify chip revision (`espefuse.py summary` / `idf.py monitor`) before enabling Secure Boot. Revisions prior to v3.0 (e.g., v1.1) support Secure Boot V1; Secure Boot V2 requires v3.0+.

---

## 11. Presentation Deck Map (`docs/btp3_presentation.tex` — 14 Slides)

1. **Title Slide** — *SRAM-PUF Centralized Hardware Authentication (BTP3)*
2. **From SRAM-PUF Characterization to Web Authentication** — BTP2 $\rightarrow$ BTP3 bridge
3. **System Architecture: Five Decoupled Components** — 5 entities + Zero Inbound Local Ports
4. **Cryptographic Key Separation Model** — 6 isolated keys
5. **On-Chip SRAM-PUF Key Reconstruction (C Firmware)** — `.noinit`, `i*7 mod 2048`, 5× Majority + Hamming(7,4), HKDF, Zeroize
6. **Device Enrollment, Host Pairing & Identity Lock** — `PAIR_BEGIN`/`COMMIT` + HTTP 409 lock
7. **Wire-Level Protocols: Serial Framing & Deterministic CBOR** — `0x4254` UART frame + 11-field CBOR challenge
8. **End-to-End Hardware Authentication Flow** — 6-step login pipeline
9. **Verification Gates & Defense-in-Depth Boundaries** — Threat matrix + `BEGIN IMMEDIATE`
10. **Rotating IDP Signing Key Vault & Device Synchronization** — `SYNC_IDP_KEY` + 4-slot NVS ring
11. **Physical Hardware & Compiled C Virtual Simulator Lab** — `esp32dev` + `esp32_sim` PTY parity
12. **Admin Manager, Registrations Portal & Persistent Cache** — Control panel & `run_demo.py`
13. **Verification Results & Conclusion** — 3/3 C, 3/3 IDP, 21/21 E2E, physical hardware verified
14. **Thank You!** — Questions & Discussion
