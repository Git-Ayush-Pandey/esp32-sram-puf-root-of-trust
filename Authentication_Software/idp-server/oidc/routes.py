"""OIDC Core 1.0 + RFC 9700 PKCE Blueprint and Discovery/Authentication UI API routes."""

from __future__ import annotations

import hashlib
import hmac
import os
import threading
import time
from typing import Any
from urllib.parse import urlencode

from flask import Blueprint, jsonify, redirect, render_template, request

from app.config import IDPConfig
from app.key_manager import IDPKeyManager
from btp3_proto.signatures import b64url_encode
from challenge_service.service import ChallengeError, ChallengeService
from credentials.routes import is_same_origin_request
from database.db import IDPDatabase
from discovery.service import AgentHub


def create_oidc_blueprint(
    config: IDPConfig,
    db: IDPDatabase,
    keys: IDPKeyManager,
    hub: AgentHub,
    challenges: ChallengeService,
    get_shutdown_callback: Any = None,
    get_quit_callback: Any = None,
    get_restart_enabled: Any = None,
) -> Blueprint:
    def _shutdown_cb():
        return get_shutdown_callback() if callable(get_shutdown_callback) else None

    def _quit_cb():
        return get_quit_callback() if callable(get_quit_callback) else None

    def _restart_enabled() -> bool:
        return bool(get_restart_enabled()) if callable(get_restart_enabled) else False
    bp = Blueprint("oidc", __name__)

    @bp.before_request
    def _csrf_origin_guard():
        # Protect state-changing browser API endpoints (/api/discovery/*, /revoke) against cross-origin CSRF
        if request.method == "POST" and request.path != "/token" and not is_same_origin_request(config):
            return jsonify({"error": "cross_origin_forbidden"}), 403
        return None

    @bp.get("/.well-known/openid-configuration")
    def openid_configuration():
        iss = config.issuer
        return jsonify(
            {
                "issuer": iss,
                "authorization_endpoint": f"{iss}/authorize",
                "token_endpoint": f"{iss}/token",
                "userinfo_endpoint": f"{iss}/userinfo",
                "jwks_uri": f"{iss}/jwks.json",
                "revocation_endpoint": f"{iss}/revoke",
                "response_types_supported": ["code"],
                "subject_types_supported": ["public"],
                "id_token_signing_alg_values_supported": ["ES256"],
                "scopes_supported": ["openid", "profile"],
                "code_challenge_methods_supported": ["S256"],
                "grant_types_supported": ["authorization_code"],
            }
        )

    @bp.get("/jwks.json")
    def jwks():
        return jsonify(keys.get_jwks())

    @bp.get("/authorize")
    def authorize():
        client_id = request.args.get("client_id", "")
        redirect_uri = request.args.get("redirect_uri", "")
        response_type = request.args.get("response_type", "")
        scope = request.args.get("scope", "")
        state = request.args.get("state", "")
        nonce = request.args.get("nonce", "")
        code_challenge = request.args.get("code_challenge", "")
        code_challenge_method = request.args.get("code_challenge_method", "")

        client = db.get_oidc_client(client_id)
        if not client or client["status"] != "active":
            return jsonify({"error": "invalid_client", "error_description": "Unknown or disabled client_id"}), 400
        if redirect_uri not in client["redirect_uris"]:
            # RFC 9700: Do NOT redirect to an unvalidated redirect_uri
            return jsonify({"error": "invalid_request", "error_description": "Exact redirect_uri mismatch"}), 400

        def _append_query(uri: str, qs: str) -> str:
            sep = "&" if "?" in uri else "?"
            return f"{uri}{sep}{qs}"

        def _err_redirect(err_code: str, desc: str):
            params = {"error": err_code, "error_description": desc}
            if state:
                params["state"] = state
            return redirect(_append_query(redirect_uri, urlencode(params)))

        if response_type != "code":
            return _err_redirect("unsupported_response_type", "Only response_type=code is supported")
        scopes = scope.split()
        allowed_scopes = set(client.get("allowed_scopes", "openid profile").split())
        if "openid" not in scopes or not set(scopes).issubset(allowed_scopes):
            return _err_redirect("invalid_scope", "Requested scope is missing openid or not permitted")
        if not state or not nonce:
            return _err_redirect("invalid_request", "state and nonce are required")
        if code_challenge_method != "S256" or not code_challenge:
            return _err_redirect("invalid_request", "PKCE S256 code_challenge is required")

        ds = db.create_discovery_session(
            client_id=client_id,
            redirect_uri=redirect_uri,
            oidc_state=state,
            oidc_nonce=nonce,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
            scope=scope,
            ttl_seconds=config.discovery_ttl_seconds,
        )
        dsid = ds["discovery_session_id"]
        db.log_protocol_event(
            stage="authorize",
            layer="oidc",
            source_component="Relying Party",
            target_component="IDP Server",
            channel="HTTPS GET /authorize",
            message_type="OIDC_AUTH_REQUEST",
            summary=f"RP '{client['client_name']}' initiated OIDC + PKCE (S256) sign-in ({dsid})",
            trace_id=dsid,
            discovery_session_id=dsid,
            outcome="ok",
            payload={
                "client_id": client_id,
                "client_name": client["client_name"],
                "redirect_uri": redirect_uri,
                "response_type": response_type,
                "scope": scope,
                "oidc_state": state,
                "oidc_nonce": nonce,
                "code_challenge_method": code_challenge_method,
                "code_challenge": code_challenge,
                "discovery_session_id": dsid,
                "expires_at": ds["expires_at"],
            },
        )
        db.log_audit(
            "OIDC_AUTHORIZE_STARTED",
            "rp_client",
            "success",
            actor_id=client_id,
            target_id=dsid,
        )
        return redirect(f"/login?discovery_session_id={dsid}")

    @bp.get("/login")
    def login_page():
        dsid = request.args.get("discovery_session_id", "")
        ds = db.get_discovery_session(dsid)
        if not ds:
            return render_template(
                "login.html",
                error="Invalid or missing discovery session.",
                ds=None,
                client=None,
                issuer=config.issuer,
                demo_url=config.demo_url,
                device_mode=config.device_mode,
                shutdown_enabled=_shutdown_cb() is not None,
                restart_enabled=_restart_enabled(),
                quit_enabled=_quit_cb() is not None,
            ), 400
        client = db.get_oidc_client(ds["client_id"])
        return render_template(
            "login.html",
            error=None,
            ds=ds,
            client=client,
            wss_url=config.wss_url,
            issuer=config.issuer,
            demo_discovery_enabled=config.enable_demo_agent_discovery,
            device_mode=config.device_mode,
            demo_url=config.demo_url,
            shutdown_enabled=_shutdown_cb() is not None,
            restart_enabled=_restart_enabled(),
            quit_enabled=_quit_cb() is not None,
        )

    @bp.post("/api/discovery/<dsid>/demo-discover")
    def demo_discover(dsid: str):
        if not config.enable_demo_agent_discovery:
            return jsonify({"error": "demo_discovery_disabled"}), 403
        ds = db.get_discovery_session(dsid)
        if not ds:
            return jsonify({"error": "unknown_discovery_session"}), 404
        if int(time.time()) > ds["expires_at"]:
            return jsonify({"error": "discovery_session_expired"}), 400
        if ds["status"] not in ("pending", "discovered"):
            return jsonify({"error": "invalid_discovery_state", "status": ds["status"]}), 409
        db.update_discovery_session(dsid, choices=[], status="pending", error_message="")
        triggered = hub.request_demo_discovery(dsid)
        return jsonify({"status": "ok" if triggered > 0 else "no_connected_agents", "triggered": triggered})

    @bp.get("/api/discovery/<dsid>/status")
    def discovery_status(dsid: str):
        ds = db.get_discovery_session(dsid)
        if not ds:
            return jsonify({"error": "unknown_discovery_session"}), 404
        now = int(time.time())
        if now > ds["expires_at"] and ds["status"] not in ("completed", "failed", "expired"):
            db.update_discovery_session(dsid, status="expired", error_message="Discovery session expired")
            ds = db.get_discovery_session(dsid) or ds

        resp = {
            "discovery_session_id": dsid,
            "status": ds["status"],
            "choices": AgentHub.sanitize_choices_for_browser(ds["choices"]),
            "error_message": ds.get("error_message"),
            "redirect_url": None,
        }
        if ds["status"] == "completed" and ds.get("auth_code"):
            qs = urlencode({"code": ds["auth_code"], "state": ds["oidc_state"]})
            sep = "&" if "?" in ds["redirect_uri"] else "?"
            resp["redirect_url"] = f"{ds['redirect_uri']}{sep}{qs}"
        return jsonify(resp)

    @bp.post("/api/discovery/<dsid>/select")
    def select_choice(dsid: str):
        body = request.get_json(silent=True)
        choice_id = body.get("choice_id", "") if isinstance(body, dict) else ""
        if not isinstance(choice_id, str) or not choice_id:
            return jsonify({"error": "missing_choice_id"}), 400
        try:
            res = challenges.initiate_challenge_for_choice(dsid, choice_id)
            return jsonify({"status": "authenticating", **res})
        except ChallengeError as exc:
            return jsonify({"error": "challenge_failed", "message": str(exc)}), 400

    @bp.post("/token")
    def token_endpoint():
        raw_json = request.get_json(silent=True)
        data = request.form if request.form else (raw_json if isinstance(raw_json, dict) else {})
        grant_type = data.get("grant_type")
        code = data.get("code", "")
        redirect_uri = data.get("redirect_uri", "")
        client_id = data.get("client_id", "")
        code_verifier = data.get("code_verifier", "")

        if grant_type != "authorization_code":
            return jsonify({"error": "unsupported_grant_type"}), 400
        if (
            not isinstance(code, str)
            or not code
            or not isinstance(redirect_uri, str)
            or not redirect_uri
            or not isinstance(client_id, str)
            or not client_id
            or not isinstance(code_verifier, str)
            or not code_verifier
        ):
            return jsonify({"error": "invalid_request"}), 400

        now = int(time.time())
        rec, err = db.consume_auth_code(code, now)
        if not rec:
            db.log_audit("OIDC_TOKEN_FAILED", "rp_client", "failure", actor_id=client_id, details={"reason": err})
            db.log_protocol_event(
                stage="oidc_token",
                layer="oidc",
                source_component="Relying Party",
                target_component="IDP Server",
                channel="HTTPS POST /token",
                message_type="OIDC_TOKEN_FAILED",
                summary=f"Token exchange rejected for client '{client_id}': {err}",
                trace_id=f"tok_{code[:12]}",
                outcome="error",
                payload={"client_id": client_id, "redirect_uri": redirect_uri, "reason": err},
            )
            return jsonify({"error": "invalid_grant", "error_description": err}), 400

        tx_rec = db.get_auth_transaction(rec["transaction_id"]) if rec.get("transaction_id") else None
        dsid_tok = str((tx_rec or {}).get("discovery_session_id") or "")
        cred_tok = str((tx_rec or {}).get("credential_id") or "")
        eff_tok_trace = dsid_tok or str(rec.get("transaction_id") or "")

        if rec["client_id"] != client_id or rec["redirect_uri"] != redirect_uri:
            db.log_protocol_event(
                stage="oidc_token",
                layer="oidc",
                source_component="Relying Party",
                target_component="IDP Server",
                channel="HTTPS POST /token",
                message_type="OIDC_TOKEN_FAILED",
                summary=f"Token exchange mismatch for client '{client_id}'",
                trace_id=eff_tok_trace,
                discovery_session_id=dsid_tok,
                transaction_id=str(rec.get("transaction_id") or ""),
                credential_id=cred_tok,
                outcome="error",
                payload={"client_id": client_id, "redirect_uri": redirect_uri, "reason": "client_id or redirect_uri mismatch"},
            )
            return jsonify({"error": "invalid_grant", "error_description": "client_id or redirect_uri mismatch"}), 400

        verifier_sha256 = hashlib.sha256(code_verifier.encode("ascii")).hexdigest()
        expected_challenge = b64url_encode(hashlib.sha256(code_verifier.encode("ascii")).digest())
        if not hmac.compare_digest(expected_challenge, rec["code_challenge"]):
            db.log_audit("OIDC_PKCE_FAILED", "rp_client", "failure", actor_id=client_id)
            db.log_protocol_event(
                stage="oidc_token",
                layer="oidc",
                source_component="Relying Party",
                target_component="IDP Server",
                channel="HTTPS POST /token",
                message_type="OIDC_PKCE_FAILED",
                summary=f"PKCE S256 verification failed for client '{client_id}'",
                trace_id=eff_tok_trace,
                discovery_session_id=dsid_tok,
                transaction_id=str(rec.get("transaction_id") or ""),
                credential_id=cred_tok,
                outcome="error",
                payload={"client_id": client_id, "expected_challenge": rec["code_challenge"], "computed_challenge": expected_challenge},
            )
            return jsonify({"error": "invalid_grant", "error_description": "PKCE verification failed"}), 400

        user = db.get_user(rec["user_id"])
        if not user or user["status"] != "active":
            return jsonify({"error": "invalid_grant", "error_description": "User inactive"}), 400

        id_claims = {
            "iss": config.issuer,
            "sub": user["user_id"],
            "aud": client_id,
            "iat": now,
            "exp": now + 600,
            "auth_time": now,
            "nonce": rec["nonce"],
            "name": user["display_name"],
            "amr": ["hwk", "puf"],
            "acr": "urn:btp3:puf:hardware",
        }
        id_token = keys.sign_id_token(id_claims)

        raw_access_token = f"at_{b64url_encode(os.urandom(32))}"
        token_hash = hashlib.sha256(raw_access_token.encode("ascii")).hexdigest()
        db.store_access_token(token_hash, user["user_id"], client_id, rec["scope"], ttl_seconds=3600)
        db.log_audit("OIDC_TOKEN_ISSUED", "rp_client", "success", actor_id=client_id, target_id=user["user_id"])
        db.log_protocol_event(
            stage="oidc_token",
            layer="oidc",
            source_component="IDP Server",
            target_component="Relying Party",
            channel="HTTPS POST /token (PKCE S256 + ES256)",
            message_type="OIDC_TOKEN_EXCHANGE",
            summary=f"PKCE S256 verified; issued ES256 ID Token for '{user['display_name']}' (amr=['hwk','puf'])",
            trace_id=eff_tok_trace,
            discovery_session_id=dsid_tok,
            transaction_id=str(rec.get("transaction_id") or ""),
            credential_id=cred_tok,
            outcome="ok",
            payload={
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "pkce_method": "S256",
                "pkce_verified": True,
                "code_challenge": rec["code_challenge"],
                "code_verifier_sha256": verifier_sha256,
                "auth_code_prefix": f"{code[:12]}...",
                "id_token_alg": "ES256",
                "id_token_kid": keys.active_oidc_kid,
                "id_token_claims": id_claims,
                "access_token_ttl_s": 3600,
            },
        )

        return jsonify(
            {
                "token_type": "Bearer",
                "expires_in": 3600,
                "access_token": raw_access_token,
                "id_token": id_token,
                "scope": rec["scope"],
            }
        )

    @bp.get("/userinfo")
    def userinfo():
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "invalid_token"}), 401
        raw_token = auth_header[7:].strip()
        token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
        tok = db.get_access_token(token_hash)
        if not tok or tok["revoked"] or int(time.time()) > tok["expires_at"]:
            return jsonify({"error": "invalid_token"}), 401
        user = db.get_user(tok["user_id"])
        if not user or user["status"] != "active":
            return jsonify({"error": "invalid_token"}), 401
        return jsonify(
            {
                "sub": user["user_id"],
                "name": user["display_name"],
                "status": user["status"],
            }
        )

    @bp.post("/revoke")
    def revoke():
        raw_json = request.get_json(silent=True)
        data = request.form if request.form else (raw_json if isinstance(raw_json, dict) else {})
        token = data.get("token")
        credential_id = data.get("credential_id")
        host_key_id = data.get("host_key_id")
        lae_key_id = data.get("lae_key_id")
        if isinstance(token, str) and token:
            token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
            db.revoke_access_token(token_hash)
        if isinstance(credential_id, str) and credential_id:
            db.set_credential_status(credential_id, "revoked")
        if isinstance(host_key_id, str) and host_key_id:
            db.set_host_pairing_status(host_key_id, "revoked")
        if isinstance(lae_key_id, str) and lae_key_id:
            db.set_lae_key_status(lae_key_id, "revoked")
        return jsonify({"status": "ok"})

    return bp
