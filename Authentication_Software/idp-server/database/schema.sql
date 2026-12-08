-- BTP3 Centralized PUF Identity Provider Schema (SQLite / PostgreSQL compatible)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    email TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS credentials (
    credential_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    device_public_key TEXT NOT NULL,
    signature_algorithm TEXT NOT NULL DEFAULT 'ECDSA-P256-SHA256',
    device_label TEXT NOT NULL,
    firmware_version TEXT NOT NULL DEFAULT '0.1.0',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'suspended')),
    last_counter INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS authenticator_instances (
    lae_key_id TEXT PRIMARY KEY,
    lae_public_key TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT 'Local Authenticator',
    key_status TEXT NOT NULL DEFAULT 'active' CHECK (key_status IN ('active', 'rotated', 'revoked')),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS host_pairings (
    host_key_id TEXT PRIMARY KEY,
    credential_id TEXT NOT NULL REFERENCES credentials(credential_id) ON DELETE CASCADE,
    lae_key_id TEXT NOT NULL REFERENCES authenticator_instances(lae_key_id) ON DELETE CASCADE,
    host_public_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked')),
    paired_at INTEGER NOT NULL,
    last_used_at INTEGER
);

CREATE TABLE IF NOT EXISTS oidc_clients (
    client_id TEXT PRIMARY KEY,
    client_name TEXT NOT NULL,
    redirect_uris_json TEXT NOT NULL,
    allowed_scopes TEXT NOT NULL DEFAULT 'openid profile',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'disabled')),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS discovery_sessions (
    discovery_session_id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL REFERENCES oidc_clients(client_id),
    redirect_uri TEXT NOT NULL,
    oidc_state TEXT NOT NULL,
    oidc_nonce TEXT NOT NULL,
    code_challenge TEXT NOT NULL,
    code_challenge_method TEXT NOT NULL,
    scope TEXT NOT NULL,
    agent_session_id TEXT,
    choices_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'discovered', 'authenticating', 'completed', 'failed', 'expired')),
    selected_transaction_id TEXT,
    auth_code TEXT,
    error_message TEXT,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_transactions (
    transaction_id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL REFERENCES oidc_clients(client_id),
    credential_id TEXT NOT NULL REFERENCES credentials(credential_id),
    user_id TEXT NOT NULL REFERENCES users(user_id),
    host_key_id TEXT NOT NULL REFERENCES host_pairings(host_key_id),
    lae_key_id TEXT NOT NULL REFERENCES authenticator_instances(lae_key_id),
    nonce_hash TEXT NOT NULL UNIQUE,
    challenge_bytes_b64 TEXT NOT NULL,
    idp_signing_kid TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'successful', 'failed', 'expired', 'consumed')),
    discovery_session_id TEXT REFERENCES discovery_sessions(discovery_session_id),
    failure_reason TEXT
);

CREATE TABLE IF NOT EXISTS auth_codes (
    code TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL REFERENCES auth_transactions(transaction_id),
    client_id TEXT NOT NULL REFERENCES oidc_clients(client_id),
    user_id TEXT NOT NULL REFERENCES users(user_id),
    redirect_uri TEXT NOT NULL,
    code_challenge TEXT NOT NULL,
    code_challenge_method TEXT NOT NULL,
    nonce TEXT NOT NULL,
    scope TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    consumed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS access_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    client_id TEXT NOT NULL REFERENCES oidc_clients(client_id),
    scope TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    revoked INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS idp_signing_keys (
    kid TEXT PRIMARY KEY,
    purpose TEXT NOT NULL CHECK (purpose IN ('challenge_sig', 'oidc_jwt')),
    public_key_pem TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'overlap', 'revoked')),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    actor_type TEXT NOT NULL,
    actor_id TEXT,
    target_id TEXT,
    outcome TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS device_cache (
    cache_id TEXT PRIMARY KEY,
    owner_name TEXT NOT NULL,
    device_number TEXT NOT NULL,
    credential_id TEXT NOT NULL UNIQUE,
    puf_fingerprint TEXT NOT NULL DEFAULT '',
    transport TEXT NOT NULL DEFAULT 'usb' CHECK (transport IN ('usb', 'virtual')),
    chip_model TEXT NOT NULL DEFAULT 'ESP32',
    port TEXT NOT NULL DEFAULT '',
    usb_serial TEXT NOT NULL DEFAULT '',
    sim_env_path TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'cached')),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS system_state (
    state_key TEXT PRIMARY KEY,
    state_json TEXT NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_credentials_user ON credentials(user_id);
CREATE INDEX IF NOT EXISTS idx_pairings_cred ON host_pairings(credential_id);
CREATE INDEX IF NOT EXISTS idx_pairings_lae ON host_pairings(lae_key_id);
CREATE INDEX IF NOT EXISTS idx_tx_discovery ON auth_transactions(discovery_session_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_cache_cred ON device_cache(credential_id);

CREATE TABLE IF NOT EXISTS protocol_logs (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    log_id TEXT NOT NULL UNIQUE,
    trace_id TEXT NOT NULL DEFAULT '',
    discovery_session_id TEXT NOT NULL DEFAULT '',
    transaction_id TEXT NOT NULL DEFAULT '',
    credential_id TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL,
    layer TEXT NOT NULL,
    source_component TEXT NOT NULL,
    target_component TEXT NOT NULL,
    channel TEXT NOT NULL,
    message_type TEXT NOT NULL,
    outcome TEXT NOT NULL DEFAULT 'ok',
    duration_ms REAL,
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    timestamp_iso TEXT NOT NULL,
    created_at_ns INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_protocol_logs_trace ON protocol_logs(trace_id, created_at_ns, seq);
CREATE INDEX IF NOT EXISTS idx_protocol_logs_dsid ON protocol_logs(discovery_session_id, created_at_ns, seq);
CREATE INDEX IF NOT EXISTS idx_protocol_logs_tx ON protocol_logs(transaction_id, created_at_ns, seq);
CREATE INDEX IF NOT EXISTS idx_protocol_logs_ts ON protocol_logs(created_at_ns DESC, seq DESC);
