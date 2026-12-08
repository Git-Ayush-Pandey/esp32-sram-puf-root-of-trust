"""IDP Administrative, Enrollment, Revocation, Key Rotation, and Audit Routes."""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import threading
import time
import uuid
from typing import Any

from flask import Blueprint, jsonify, render_template, request

from app.config import IDPConfig
from app.key_manager import IDPKeyManager
from btp3_proto.signatures import b64url_decode, b64url_encode, public_key_from_raw, verify_p256_raw
from database.db import IDPDatabase
from discovery.service import AgentHub, VerifiedDeviceBinding


class SimpleRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, list[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            # Prune stale keys periodically to bound memory growth
            if len(self._hits) > 1024:
                stale = [k for k, ts_list in self._hits.items() if not any(t > cutoff for t in ts_list)]
                for k in stale:
                    del self._hits[k]
            bucket = [t for t in self._hits.get(key, []) if t > cutoff]
            if len(bucket) >= self.max_requests:
                self._hits[key] = bucket
                return False
            bucket.append(now)
            self._hits[key] = bucket
            return True


def is_same_origin_request(config: IDPConfig) -> bool:
    """Reject cross-origin browser state-changing requests when an Origin header is supplied."""
    origin = request.headers.get("Origin")
    if not origin:
        return True
    allowed = {config.issuer.rstrip("/"), request.host_url.rstrip("/")}
    return origin.rstrip("/") in allowed


def _json_dict() -> dict[str, Any]:
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def _enrich_probe_result(db: IDPDatabase, res: dict[str, Any], vm: Any = None) -> dict[str, Any]:
    """Attach registered user, device label, policy status, and PUF fingerprint to scanned ports."""
    connected_ids = sorted(res["devices"].keys())
    enriched_scanned: list[dict[str, Any]] = []
    for entry in res.get("scanned_devices", []):
        item = dict(entry)
        rep_cid = item.pop("reported_credential_id", None)
        if vm is not None and item.get("port") and hasattr(vm, "get_slot_info"):
            slot_info = vm.get_slot_info(str(item["port"]))
            if slot_info and slot_info.get("virtual_device_id"):
                item["virtual_device_id"] = slot_info["virtual_device_id"]
        if isinstance(rep_cid, str) and rep_cid and rep_cid != "cred_esp32_unprovisioned":
            cred = db.get_credential(rep_cid)
            if cred:
                user = db.get_user(cred["user_id"])
                item["credential_id"] = cred["credential_id"]
                item["registered_user"] = user["display_name"] if user else ""
                item["device_label"] = cred["device_label"]
                item["credential_status"] = cred["status"]
                item["last_counter"] = cred["last_counter"]
                try:
                    item["puf_fingerprint"] = hashlib.sha256(
                        b64url_decode(cred["device_public_key"])
                    ).hexdigest()[:16]
                except Exception:
                    item["puf_fingerprint"] = ""
        item["device_id"] = item.get("credential_id") or item.get("virtual_device_id") or ""
        enriched_scanned.append(item)
    return {
        "agent_count": res["agent_count"],
        "roundtrip_ms": res["roundtrip_ms"],
        "connected_credentials": connected_ids,
        "devices": res["devices"],
        "scanned_devices": enriched_scanned,
        "unresponsive_ports": list(res.get("unresponsive_ports", [])),
    }


def create_admin_blueprint(
    config: IDPConfig,
    db: IDPDatabase,
    keys: IDPKeyManager,
    hub: AgentHub | None = None,
    virtual_manager: Any = None,
    get_virtual_manager: Any = None,
    get_shutdown_callback: Any = None,
    get_quit_callback: Any = None,
    get_restart_enabled: Any = None,
    get_ready: Any = None,
) -> Blueprint:
    def _vm():
        return get_virtual_manager() if callable(get_virtual_manager) else virtual_manager

    def _shutdown_cb():
        return get_shutdown_callback() if callable(get_shutdown_callback) else None

    def _quit_cb():
        return get_quit_callback() if callable(get_quit_callback) else None

    def _restart_enabled() -> bool:
        return bool(get_restart_enabled()) if callable(get_restart_enabled) else False

    def _is_ready() -> bool:
        return bool(get_ready()) if callable(get_ready) else True
    bp = Blueprint("admin", __name__)
    limiter = SimpleRateLimiter(config.rate_limit_max_requests, config.rate_limit_window_seconds)
    enrollment_nonces: dict[str, tuple[str, int]] = {}
    nonce_lock = threading.Lock()

    @bp.before_request
    def _csrf_origin_guard():
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and not is_same_origin_request(config):
            return jsonify({"error": "cross_origin_forbidden"}), 403
        return None

    @bp.get("/")
    def index():
        return render_template(
            "admin.html",
            issuer=config.issuer,
            wss_url=config.wss_url,
            device_mode=config.device_mode,
            demo_url=config.demo_url,
            shutdown_enabled=_shutdown_cb() is not None,
            restart_enabled=_restart_enabled(),
            quit_enabled=_quit_cb() is not None,
        )

    @bp.get("/register")
    def register_page():
        return render_template(
            "register.html",
            issuer=config.issuer,
            wss_url=config.wss_url,
            device_mode=config.device_mode,
            demo_url=config.demo_url,
            shutdown_enabled=_shutdown_cb() is not None,
            restart_enabled=_restart_enabled(),
            quit_enabled=_quit_cb() is not None,
        )

    @bp.get("/registrations")
    def registrations_page():
        return render_template(
            "registrations.html",
            issuer=config.issuer,
            wss_url=config.wss_url,
            device_mode=config.device_mode,
            demo_url=config.demo_url,
            shutdown_enabled=_shutdown_cb() is not None,
            restart_enabled=_restart_enabled(),
            quit_enabled=_quit_cb() is not None,
        )

    @bp.get("/logs")
    def logs_page():
        return render_template(
            "logs.html",
            issuer=config.issuer,
            wss_url=config.wss_url,
            device_mode=config.device_mode,
            demo_url=config.demo_url,
            shutdown_enabled=_shutdown_cb() is not None,
            restart_enabled=_restart_enabled(),
            quit_enabled=_quit_cb() is not None,
        )

    @bp.post("/api/shutdown")
    def shutdown_portal():
        cb = _shutdown_cb()
        if not callable(cb):
            return jsonify({"error": "shutdown_not_configured", "message": "Shutdown handler is disabled in this mode"}), 404
        restart_avail = _restart_enabled()
        db.log_audit("PORTAL_SHUTDOWN_REQUESTED", "admin", "success", details={"source": "idp_portal", "restart_available": restart_avail})
        db.write_state_snapshot({"stopped_at": int(time.time())})
        threading.Timer(0.15, cb).start()
        return jsonify({
            "status": "shutting_down",
            "restart_available": restart_avail,
            "message": "Stopping all BTP3 servers, virtual ESP32 simulators, and agent processes.",
        })

    @bp.post("/api/quit")
    def quit_portal():
        cb = _quit_cb()
        if not callable(cb):
            return jsonify({"error": "quit_not_configured", "message": "Quit handler is disabled in this mode"}), 404
        db.log_audit("PORTAL_QUIT_REQUESTED", "admin", "success", details={"source": "idp_portal"})
        db.write_state_snapshot({"stopped_at": int(time.time())})
        threading.Timer(0.15, cb).start()
        return jsonify({
            "status": "quitting",
            "message": "Terminating BTP3 launcher and releasing all ports.",
        })

    @bp.get("/health")
    def health():
        if not _is_ready():
            return jsonify({"status": "starting", "ready": False, "issuer": config.issuer, "wss_url": config.wss_url}), 503
        return jsonify({"status": "ok", "ready": True, "issuer": config.issuer, "wss_url": config.wss_url})

    @bp.get("/api/keys/idp-challenge")
    def idp_challenge_keys():
        vault = keys.get_key_vault_summary()
        vault["connected_agents"] = hub.active_agent_count() if hub else 0
        return jsonify(vault)

    @bp.post("/api/keys/rotate-challenge")
    def rotate_challenge_key():
        body = _json_dict()
        raw_kid = body.get("kid")
        purpose = str(body.get("purpose") or "challenge_sig").strip()
        sync_connected = bool(body.get("sync_connected", True))
        if raw_kid is not None and not isinstance(raw_kid, str):
            return jsonify({"error": "invalid kid"}), 400
        if purpose not in ("challenge_sig", "oidc_jwt", "both"):
            return jsonify({"error": "invalid purpose"}), 400
        rotated: dict[str, str] = {}
        try:
            if purpose in ("challenge_sig", "both"):
                rotated["challenge_sig"] = keys.rotate_challenge_key(raw_kid if purpose == "challenge_sig" else None)
            if purpose in ("oidc_jwt", "both"):
                rotated["oidc_jwt"] = keys.rotate_oidc_key(raw_kid if purpose == "oidc_jwt" else None)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        sync_res: dict[str, Any] | None = None
        if purpose in ("challenge_sig", "both") and sync_connected and hub:
            sync_res = hub.sync_idp_key_to_agents(
                idp_signing_kid=keys.active_challenge_kid,
                idp_public_key_raw_b64=keys.active_challenge_public_raw_b64(),
                sync_devices=True,
            )
            keys.record_sync_result(sync_res)

        vault = keys.get_key_vault_summary()
        vault["rotated"] = rotated
        vault["sync"] = sync_res
        vault["connected_agents"] = hub.active_agent_count() if hub else 0
        db.log_protocol_event(
            stage="key_rotation",
            layer="crypto",
            source_component="Admin Control Panel",
            target_component="IDP Key Vault",
            channel="IDP Key Rotation API",
            message_type="IDP_KEY_ROTATED",
            summary=f"Rotated IDP signing key(s): {', '.join(f'{k}={v}' for k, v in rotated.items())}",
            trace_id=f"rot_{uuid.uuid4().hex[:12]}",
            outcome="ok",
            payload={"rotated": rotated, "sync": sync_res},
        )
        return jsonify(vault)

    @bp.post("/api/keys/sync")
    def sync_active_challenge_key():
        if not hub:
            return jsonify({"error": "no_agent_hub", "message": "Agent gateway unavailable"}), 503
        body = _json_dict()
        sync_devices = bool(body.get("sync_devices", True))
        sync_res = hub.sync_idp_key_to_agents(
            idp_signing_kid=keys.active_challenge_kid,
            idp_public_key_raw_b64=keys.active_challenge_public_raw_b64(),
            sync_devices=sync_devices,
        )
        keys.record_sync_result(sync_res)
        vault = keys.get_key_vault_summary()
        vault["sync"] = sync_res
        vault["connected_agents"] = hub.active_agent_count()
        return jsonify(vault)

    @bp.post("/api/keys/revoke")
    def revoke_signing_key():
        body = _json_dict()
        kid = str(body.get("kid") or "").strip()
        purpose = str(body.get("purpose") or "challenge_sig").strip()
        if not kid:
            return jsonify({"error": "kid_required", "message": "Key ID is required"}), 400
        try:
            revoked = keys.revoke_key(kid, purpose=purpose)
        except KeyError as exc:
            return jsonify({"error": "key_not_found", "message": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"error": "revoke_rejected", "message": str(exc)}), 400
        vault = keys.get_key_vault_summary()
        vault["connected_agents"] = hub.active_agent_count() if hub else 0
        return jsonify({"status": "ok", "revoked": revoked, **vault})

    @bp.post("/api/keys/auto-rotate")
    def configure_auto_rotate_keys():
        body = _json_dict()
        raw_interval = body.get("interval_seconds", 0)
        try:
            interval = int(raw_interval)
        except (TypeError, ValueError):
            return jsonify({"error": "invalid_interval", "message": "interval_seconds must be an integer"}), 400
        include_oidc = bool(body.get("include_oidc", False))
        sync_connected = bool(body.get("sync_connected", True))
        try:
            auto_cfg = keys.configure_auto_rotation(
                interval,
                include_oidc=include_oidc,
                sync_connected=sync_connected,
            )
        except ValueError as exc:
            return jsonify({"error": "invalid_interval", "message": str(exc)}), 400
        vault = keys.get_key_vault_summary()
        vault["status"] = "ok"
        vault["auto_rotate"] = auto_cfg
        vault["connected_agents"] = hub.active_agent_count() if hub else 0
        return jsonify(vault)

    @bp.post("/api/enrollment/nonce")
    def issue_enrollment_nonce():
        ip = request.remote_addr or "local"
        if not limiter.allow(f"enroll_nonce:{ip}"):
            db.log_audit("RATE_LIMITED", "http", "blocked", actor_id=ip)
            return jsonify({"error": "rate_limited"}), 429
        nid = f"en_{uuid.uuid4().hex[:16]}"
        nonce = b64url_encode(os.urandom(32))
        now = int(time.time())
        with nonce_lock:
            expired = [k for k, (_, exp) in enrollment_nonces.items() if now > exp]
            for k in expired:
                del enrollment_nonces[k]
            enrollment_nonces[nid] = (nonce, now + 180)
        return jsonify({"nonce_id": nid, "nonce": nonce})

    def _consume_pop_nonce(nonce_id: str | None) -> str | None:
        if not nonce_id:
            return None
        with nonce_lock:
            item = enrollment_nonces.pop(nonce_id, None)
        if not item:
            return None
        nonce, exp = item
        if int(time.time()) > exp:
            return None
        return nonce

    @bp.get("/api/users")
    def list_users():
        return jsonify({"users": db.list_users()})

    @bp.post("/api/users")
    def create_user():
        body = _json_dict()
        raw_name = body.get("display_name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not name:
            return jsonify({"error": "display_name required"}), 400
        email = body.get("email")
        user_id = body.get("user_id")
        if (email is not None and not isinstance(email, str)) or (user_id is not None and not isinstance(user_id, str)):
            return jsonify({"error": "invalid field types"}), 400
        try:
            user = db.create_user(name, email=email, user_id=user_id)
        except sqlite3.IntegrityError:
            return jsonify({"error": "user_already_exists"}), 409
        return jsonify({"user": user}), 201

    @bp.post("/api/users/<user_id>/status")
    def update_user_status(user_id: str):
        body = _json_dict()
        status = body.get("status")
        if status not in ("active", "suspended", "deleted"):
            return jsonify({"error": "invalid status"}), 400
        if not db.set_user_status(user_id, status):
            return jsonify({"error": "not_found"}), 404
        return jsonify({"status": "ok"})

    @bp.get("/api/credentials")
    def list_credentials():
        live_map = hub.connected_credential_snapshot() if hub else {}
        cache_by_cred = {
            str(item.get("credential_id") or ""): item for item in db.list_device_cache()
        }
        pairings_by_cred: dict[str, list[dict[str, Any]]] = {}
        for p in db.list_host_pairings():
            pairings_by_cred.setdefault(str(p.get("credential_id") or ""), []).append(p)

        creds = []
        for row in db.list_credentials():
            item = dict(row)
            cid = str(item["credential_id"])
            live = live_map.get(cid)
            cached = cache_by_cred.get(cid)
            pairings = pairings_by_cred.get(cid, [])
            active_pairings = sum(1 for p in pairings if p.get("status") == "active")
            try:
                puf_fp = hashlib.sha256(b64url_decode(str(item["device_public_key"]))).hexdigest()[:16]
            except Exception:
                puf_fp = cached.get("puf_fingerprint", "") if cached else ""
            item["live_connected"] = live is not None
            item["puf_fingerprint"] = puf_fp
            item["locked_identity"] = item.get("status") == "active"
            item["cache_id"] = cached.get("cache_id", "") if cached else ""
            item["owner_name"] = item.get("display_name") or (cached.get("owner_name", "") if cached else "")
            item["device_number"] = cached.get("device_number", "") if cached else item.get("device_label", "")
            item["port"] = (live or {}).get("port") or (cached.get("port", "") if cached else "")
            item["transport"] = (
                "virtual"
                if (item["port"].startswith("/dev/ttys") or item["port"].startswith("/dev/pts/"))
                else ((cached.get("transport", "usb") if cached else "usb"))
            )
            item["chip_model"] = (cached.get("chip_model", "ESP32") if cached else "ESP32")
            item["active_pairings"] = active_pairings
            item["total_pairings"] = len(pairings)
            creds.append(item)
        return jsonify({"credentials": creds})

    @bp.post("/api/devices/probe")
    def probe_devices():
        if not hub:
            return jsonify({"agent_count": 0, "roundtrip_ms": 0, "connected_credentials": [], "devices": {}, "scanned_devices": [], "unresponsive_ports": []})
        res = hub.probe_connected_devices(timeout_s=3.5)
        payload = _enrich_probe_result(db, res, vm=_vm())
        db.log_audit(
            "HARDWARE_PROBE",
            "admin",
            "success" if payload["connected_credentials"] else "empty",
            details={
                "agent_count": payload["agent_count"],
                "connected_credentials": payload["connected_credentials"],
                "scanned_count": len(payload["scanned_devices"]),
                "unresponsive_ports": [u.get("port") for u in payload["unresponsive_ports"]],
                "roundtrip_ms": payload["roundtrip_ms"],
            },
        )
        return jsonify(payload)

    @bp.get("/api/virtual-devices")
    def list_virtual_devices():
        vm = _vm()
        return jsonify({"enabled": vm is not None, "devices": vm.list_devices() if vm else []})

    @bp.post("/api/virtual-devices")
    def control_virtual_devices():
        vm = _vm()
        if vm is None:
            return jsonify({"error": "virtual_manager_disabled", "message": "Virtual ESP32 pool is not active in this mode"}), 400
        body = _json_dict()
        action = body.get("action")
        if action not in ("spawn_blank", "spawn_demo", "spawn_custom", "remove", "clear"):
            return jsonify({"error": "invalid_action"}), 400
        detail: dict[str, Any] = {"action": action}
        try:
            if action == "spawn_blank":
                raw_cnt = body.get("count", 1)
                cnt = int(raw_cnt) if not isinstance(raw_cnt, bool) else 1
                raw_id = body.get("device_id")
                dev_id = str(raw_id) if isinstance(raw_id, str) and raw_id.strip() else None
                res_dev = vm.spawn_blank(count=cnt, device_id=dev_id)
                if isinstance(res_dev, list):
                    detail["devices"] = res_dev
                else:
                    detail["device"] = res_dev
            elif action == "spawn_demo":
                dev = vm.spawn_demo(reactivate_if_revoked=bool(body.get("reactivate", False)))
                detail["device"] = dev
            elif action == "spawn_custom":
                raw_cnt = body.get("count", 1)
                cnt = int(raw_cnt) if not isinstance(raw_cnt, bool) else 1
                raw_id = body.get("device_id")
                dev_id = str(raw_id) if isinstance(raw_id, str) else None
                raw_owner = body.get("owner_name")
                owner = str(raw_owner) if isinstance(raw_owner, str) else None
                raw_lbl = body.get("device_label")
                lbl = str(raw_lbl) if isinstance(raw_lbl, str) else None
                provisioned = bool(body.get("provisioned", True))
                devs = vm.spawn_custom(
                    device_id=dev_id,
                    owner_name=owner,
                    device_label=lbl,
                    count=cnt,
                    provisioned=provisioned,
                )
                detail["devices"] = devs
                if len(devs) == 1:
                    detail["device"] = devs[0]
            elif action == "remove":
                port = body.get("port")
                if not isinstance(port, str) or not port:
                    return jsonify({"error": "port_required"}), 400
                if not vm.remove_port(port):
                    return jsonify({"error": "not_found", "message": f"No active virtual ESP32 on {port}"}), 404
                detail["port"] = port
            elif action == "clear":
                detail["removed"] = vm.clear_all()
        except ValueError as exc:
            return jsonify({"error": "invalid_virtual_device_request", "message": str(exc)}), 409

        probe_payload = _enrich_probe_result(db, hub.probe_connected_devices(timeout_s=3.5), vm=vm) if hub else {
            "agent_count": 0, "roundtrip_ms": 0, "connected_credentials": [], "devices": {}, "scanned_devices": [], "unresponsive_ports": []
        }
        db.log_audit("VIRTUAL_DEVICE_ACTION", "admin", "success", details=detail)
        return jsonify({"status": "ok", **detail, "probe": probe_payload})

    @bp.post("/api/devices/enroll-port")
    def enroll_device_port():
        if not hub:
            return jsonify({"error": "no_agent_hub", "message": "Agent gateway unavailable"}), 503
        body = _json_dict()
        port = body.get("port")
        raw_name = body.get("display_name")
        raw_label = body.get("device_label")
        raw_custom_id = body.get("device_id") or body.get("credential_id")
        force = bool(body.get("force", True))

        if not isinstance(port, str) or not port.strip():
            return jsonify({"error": "port_required", "message": "Serial/USB port is required"}), 400
        port = port.strip()
        display_name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not display_name or len(display_name) > 80:
            return jsonify({"error": "display_name_required", "message": "Enter a valid user name (1-80 characters)"}), 400

        if raw_custom_id is not None and isinstance(raw_custom_id, str) and raw_custom_id.strip():
            custom_cid = raw_custom_id.strip()
            if custom_cid == "cred_esp32_unprovisioned" or not re.fullmatch(r"[A-Za-z0-9_.-]{2,48}", custom_cid):
                return jsonify({"error": "invalid_device_id", "message": "Device ID must be 2-48 characters ([A-Za-z0-9_.-])"}), 400
            if db.get_credential(custom_cid):
                return jsonify({"error": "device_id_exists", "message": f"Device ID '{custom_cid}' already exists in registry"}), 409
            credential_id = custom_cid
        else:
            credential_id = f"cred_esp32_{uuid.uuid4().hex[:10]}"

        active_kid = keys.active_challenge_kid
        key_meta = keys.get_challenge_public_keys().get(active_kid)
        if not key_meta:
            return jsonify({"error": "missing_challenge_key", "message": "No active IDP challenge key"}), 500
        idp_pk_raw = bytes.fromhex(key_meta["public_key_raw_hex"])

        enrollment_nonce = b64url_encode(os.urandom(24))
        locked_ids = [c["credential_id"] for c in db.list_credentials() if c["status"] == "active"]

        try:
            res = hub.enroll_device_on_port(
                port=port,
                credential_id=credential_id,
                enrollment_nonce=enrollment_nonce,
                idp_signing_kid=active_kid,
                idp_public_key_raw_b64=b64url_encode(idp_pk_raw),
                force=force,
                locked_credential_ids=locked_ids,
            )
        except Exception as exc:
            return jsonify({"error": "agent_rpc_failed", "message": str(exc)}), 502

        if res.get("status") != "ok":
            err_code = str(res.get("error") or "usb_enroll_failed")
            if err_code == "registered_device_locked":
                existing_cid = str(res.get("existing_credential_id") or "")
                db.log_audit(
                    "REGISTERED_RENAME_BLOCKED",
                    "admin",
                    "blocked",
                    target_id=existing_cid,
                    details={"port": port, "attempted_name": display_name},
                )
                return (
                    jsonify(
                        {
                            "error": "registered_device_locked",
                            "credential_id": existing_cid,
                            "message": str(
                                res.get("message")
                                or "Registered ESP32 identity cannot be renamed. Delete the registration first."
                            ),
                        }
                    ),
                    409,
                )
            return jsonify({"error": "usb_enroll_failed", "message": str(res.get("error") or "Enrollment failed")}), 400

        lae_key_id = str(res.get("lae_key_id") or "")
        lae = db.get_authenticator_instance(lae_key_id)
        if not lae or lae["key_status"] != "active":
            return jsonify({"error": "inactive_or_unknown_lae", "message": "Local Authenticator host is not active"}), 403

        try:
            dev_pk_raw = b64url_decode(str(res["device_public_key_b64"]))
            dev_pk = public_key_from_raw(dev_pk_raw)
            dev_pop_sig = b64url_decode(str(res["pop_signature_b64"]))
            host_kid = str(res["host_key_id"])
            host_pk_raw = b64url_decode(str(res["host_public_key_b64"]))
            host_pk = public_key_from_raw(host_pk_raw)
            host_pop_sig = b64url_decode(str(res["host_pop_signature_b64"]))
        except Exception as exc:
            return jsonify({"error": "invalid_enroll_payload", "message": str(exc)}), 400

        if not verify_p256_raw(dev_pk, f"BTP3-ENROLL-DEVICE-V1|{enrollment_nonce}".encode("utf-8"), dev_pop_sig):
            return jsonify({"error": "device_pop_failed", "message": "ESP32 PUF proof-of-possession signature failed"}), 400
        if not verify_p256_raw(
            host_pk,
            f"BTP3-REGISTER-HOST-V1|{enrollment_nonce}|{host_kid}".encode("utf-8"),
            host_pop_sig,
        ):
            return jsonify({"error": "host_pop_failed", "message": "Host pairing proof-of-possession failed"}), 400

        old_cred_id = res.get("old_credential_id")
        if (
            isinstance(old_cred_id, str)
            and old_cred_id
            and old_cred_id != "cred_esp32_unprovisioned"
            and old_cred_id != credential_id
            and db.get_credential(old_cred_id)
        ):
            db.set_credential_status(old_cred_id, "revoked")
            hub.invalidate_bindings(credential_id=old_cred_id)
            for p in db.list_host_pairings():
                if p["credential_id"] == old_cred_id and p["status"] == "active":
                    db.set_host_pairing_status(p["host_key_id"], "revoked")

        chip_model = str(res.get("chip_model") or "ESP32")
        fw_ver = str(res.get("firmware_version") or "0.1.0")
        custom_label = raw_label.strip() if isinstance(raw_label, str) and raw_label.strip() else ""
        device_number = custom_label or f"{display_name}'s {chip_model}"
        device_label = f"{custom_label} ({chip_model}, {port})" if custom_label else f"{display_name}'s {chip_model} ({port})"

        user = db.create_user(display_name)
        cred = db.create_credential(
            user_id=user["user_id"],
            device_public_key_b64=str(res["device_public_key_b64"]),
            device_label=device_label,
            firmware_version=fw_ver,
            credential_id=credential_id,
        )
        pairing = db.create_host_pairing(
            credential_id=credential_id,
            lae_key_id=lae_key_id,
            host_public_key_b64=str(res["host_public_key_b64"]),
            host_key_id=host_kid,
        )

        puf_fp = hashlib.sha256(dev_pk_raw).hexdigest()[:16]
        sram_ones_pct = int(res.get("sram_ones_pct") or 50)
        key_version = int(res.get("key_version") or 1)
        transport_val = str(res.get("transport") or ("virtual" if (port.startswith("/dev/ttys") or port.startswith("/dev/pts/")) else "usb"))
        usb_serial_val = str(res.get("usb_serial") or "")

        vm = _vm()
        sim_env_path = ""
        if vm is not None and transport_val == "virtual" and hasattr(vm, "update_slot_after_enroll"):
            sim_env_path = str(vm.update_slot_after_enroll(port, credential_id) or "")

        cache_entry = db.upsert_device_cache(
            owner_name=display_name,
            device_number=device_number,
            credential_id=credential_id,
            puf_fingerprint=puf_fp,
            transport=transport_val,
            chip_model=chip_model,
            port=port,
            usb_serial=usb_serial_val,
            sim_env_path=sim_env_path,
            status="active",
        )

        agent_sid = str(res.get("agent_session_id") or "")
        if agent_sid:
            hub.bind_verified_device(
                agent_sid,
                VerifiedDeviceBinding(
                    credential_id=credential_id,
                    host_key_id=host_kid,
                    lae_key_id=lae_key_id,
                    user_id=user["user_id"],
                    display_name=display_name,
                    device_label=device_label,
                    firmware_version=fw_ver,
                    port=port,
                    usb_serial=usb_serial_val,
                    transport=transport_val,
                ),
            )

        db.log_audit(
            "USB_PUF_ENROLLED",
            "admin",
            "success",
            actor_id=user["user_id"],
            target_id=credential_id,
            details={
                "port": port,
                "puf_fingerprint": puf_fp,
                "sram_ones_pct": sram_ones_pct,
                "key_version": key_version,
            },
        )
        return jsonify(
            {
                "status": "ok",
                "user": user,
                "credential": cred,
                "pairing": pairing,
                "cache_entry": cache_entry,
                "puf_fingerprint": puf_fp,
                "sram_ones_pct": sram_ones_pct,
                "key_version": key_version,
            }
        ), 201

    @bp.post("/api/credentials/enroll")
    def enroll_credential():
        body = _json_dict()
        user_id = body.get("user_id")
        device_pk_b64 = body.get("device_public_key")
        raw_label = body.get("device_label")
        device_label = raw_label.strip() if isinstance(raw_label, str) and raw_label.strip() else "ESP32 PUF Device"
        credential_id = body.get("credential_id")
        firmware_version = body.get("firmware_version", "0.1.0")
        nonce_id = body.get("nonce_id")
        pop_sig_b64 = body.get("pop_signature")

        if not isinstance(user_id, str) or not user_id or not isinstance(device_pk_b64, str) or not device_pk_b64:
            return jsonify({"error": "user_id and device_public_key are required"}), 400
        if credential_id is not None and not isinstance(credential_id, str):
            return jsonify({"error": "invalid credential_id"}), 400
        if not isinstance(firmware_version, str):
            return jsonify({"error": "invalid firmware_version"}), 400
        if not db.get_user(user_id):
            return jsonify({"error": "unknown user_id"}), 404

        try:
            pk_raw = b64url_decode(device_pk_b64)
            pk = public_key_from_raw(pk_raw)
        except Exception as exc:
            return jsonify({"error": f"invalid device_public_key: {exc}"}), 400

        # Proof-of-possession is mandatory for HTTP enrollment
        nonce = _consume_pop_nonce(nonce_id if isinstance(nonce_id, str) else None)
        if not nonce or not isinstance(pop_sig_b64, str) or not pop_sig_b64:
            return jsonify({"error": "invalid or expired enrollment nonce"}), 400
        try:
            sig = b64url_decode(pop_sig_b64)
        except Exception:
            return jsonify({"error": "invalid pop_signature"}), 400
        msg = f"BTP3-ENROLL-DEVICE-V1|{nonce}".encode("utf-8")
        if not verify_p256_raw(pk, msg, sig):
            return jsonify({"error": "device proof-of-possession failed"}), 400

        try:
            cred = db.create_credential(
                user_id=user_id,
                device_public_key_b64=device_pk_b64,
                device_label=device_label,
                firmware_version=firmware_version,
                credential_id=credential_id,
            )
        except sqlite3.IntegrityError:
            return jsonify({"error": "credential_already_exists"}), 409
        u_row = db.get_user(user_id)
        db.upsert_device_cache(
            owner_name=str(u_row["display_name"] if u_row else user_id),
            device_number=device_label.split(" (", 1)[0] if " (" in device_label else device_label,
            credential_id=cred["credential_id"],
            puf_fingerprint=hashlib.sha256(pk_raw).hexdigest()[:16],
            transport="usb",
            chip_model="ESP32-D0WDQ6",
            status="active",
        )
        return jsonify({"credential": cred}), 201

    @bp.delete("/api/credentials/<credential_id>")
    def delete_credential(credential_id: str):
        deleted = db.delete_credential_permanently(credential_id)
        if not deleted:
            return jsonify({"error": "not_found", "message": f"Credential {credential_id} not found"}), 404
        if hub:
            hub.invalidate_bindings(credential_id=credential_id)
        vm = _vm()
        cache_entry = deleted.get("cache_entry") or {}
        if vm is not None and hasattr(vm, "remove_by_credential"):
            vm.remove_by_credential(credential_id, delete_env=True)
        return jsonify({"status": "ok", "credential_id": credential_id, "deleted": deleted, "cache_entry": cache_entry})

    @bp.get("/api/cache")
    def get_cache_entries():
        entries = db.list_device_cache()
        vslots = db.get_system_state("virtual_slots", [])
        return jsonify({
            "entries": entries,
            "virtual_slots": vslots,
            "snapshot": db.build_system_snapshot(),
        })

    @bp.post("/api/cache")
    def add_cache_entry():
        body = _json_dict()
        raw_owner = body.get("owner_name")
        raw_dev = body.get("device_number")
        owner_name = raw_owner.strip() if isinstance(raw_owner, str) else ""
        device_number = raw_dev.strip() if isinstance(raw_dev, str) else ""
        if not owner_name or len(owner_name) > 80:
            return jsonify({"error": "owner_name_required", "message": "Enter a valid owner name (1-80 chars)"}), 400
        if not device_number or len(device_number) > 80:
            return jsonify({"error": "device_number_required", "message": "Enter a designated device number/label (1-80 chars)"}), 400

        cred_id = str(body.get("credential_id") or "").strip()
        port = str(body.get("port") or "").strip()
        puf_fp = str(body.get("puf_fingerprint") or "").strip()
        transport = str(body.get("transport") or "").strip()
        chip_model = str(body.get("chip_model") or "ESP32").strip()
        usb_serial = str(body.get("usb_serial") or "").strip()

        if port and not transport:
            transport = "virtual" if (port.startswith("/dev/ttys") or port.startswith("/dev/pts/")) else "usb"
        if not transport:
            transport = "usb"

        # Enrich from connected port or existing DB credential if provided
        if port and hub and (not cred_id or not usb_serial):
            probe = hub.probe_connected_devices(timeout_s=2.5)
            for sc in probe.get("scanned_devices", []):
                if sc.get("port") == port:
                    rep_cid = str(sc.get("reported_credential_id") or "")
                    if not cred_id and rep_cid and rep_cid != "cred_esp32_unprovisioned":
                        cred_id = rep_cid
                    usb_serial = usb_serial or str(sc.get("usb_serial") or "")
                    transport = str(sc.get("transport") or transport)
                    break

        if not cred_id:
            cred_id = f"cred_cache_{uuid.uuid4().hex[:10]}"

        existing_cred = db.get_credential(cred_id)
        if existing_cred:
            db.log_audit(
                "REGISTERED_RENAME_BLOCKED",
                "admin",
                "blocked",
                target_id=cred_id,
                details={"attempted_name": owner_name, "attempted_device_number": device_number},
            )
            return (
                jsonify(
                    {
                        "error": "registered_device_locked",
                        "credential_id": cred_id,
                        "message": (
                            f"ESP32 '{cred_id}' is already registered ({existing_cred.get('device_label')}) and its name cannot be edited or renamed. "
                            "Delete the registration first to register under a new name."
                        ),
                    }
                ),
                409,
            )

        if port:
            for item in db.list_device_cache():
                cached_cid = str(item.get("credential_id") or "")
                if item.get("port") == port and cached_cid and db.get_credential(cached_cid):
                    return (
                        jsonify(
                            {
                                "error": "registered_device_locked",
                                "credential_id": cached_cid,
                                "message": (
                                    f"Port {port} currently holds registered ESP32 '{cached_cid}' and cannot be renamed. "
                                    "Delete the registration first."
                                ),
                            }
                        ),
                        409,
                    )

        status = "cached"

        entry = db.upsert_device_cache(
            owner_name=owner_name,
            device_number=device_number,
            credential_id=cred_id,
            puf_fingerprint=puf_fp,
            transport=transport,
            chip_model=chip_model,
            port=port,
            usb_serial=usb_serial,
            status=status,
        )
        return jsonify({"status": "ok", "entry": entry, "snapshot": db.build_system_snapshot()}), 201

    @bp.delete("/api/cache/<cache_id>")
    def remove_cache_entry(cache_id: str):
        purge = request.args.get("purge", "1") != "0"
        entry = db.delete_device_cache(cache_id, purge_credential=purge)
        if not entry:
            return jsonify({"error": "not_found", "message": f"Cache entry {cache_id} not found"}), 404
        if purge and hub:
            hub.invalidate_bindings(credential_id=entry["credential_id"])
        vm = _vm()
        if purge and vm is not None and hasattr(vm, "remove_by_credential"):
            vm.remove_by_credential(entry["credential_id"], delete_env=True)
        return jsonify({"status": "ok", "deleted": entry, "snapshot": db.build_system_snapshot()})

    @bp.post("/api/system-state/save")
    def save_system_state_now():
        snap = db.write_state_snapshot({"manual_save_at": int(time.time())})
        return jsonify({"status": "ok", "snapshot": snap})

    @bp.post("/api/credentials/<credential_id>/status")
    def set_cred_status(credential_id: str):
        body = _json_dict()
        status = body.get("status")
        if status not in ("active", "revoked", "suspended"):
            return jsonify({"error": "invalid status"}), 400
        if not db.set_credential_status(credential_id, status):
            return jsonify({"error": "not_found"}), 404
        resp: dict[str, Any] = {"status": "ok"}
        if status != "active" and hub:
            hub.invalidate_bindings(credential_id=credential_id)
        if status == "active" and hub:
            probe = hub.probe_connected_devices(timeout_s=3.0)
            resp["live_connected"] = credential_id in probe["devices"]
            resp["roundtrip_ms"] = probe["roundtrip_ms"]
            resp["agent_count"] = probe["agent_count"]
        return jsonify(resp)

    @bp.get("/api/lae")
    def list_lae():
        return jsonify({"authenticators": db.list_authenticator_instances()})

    @bp.post("/api/lae/register")
    def register_lae():
        body = _json_dict()
        pk_b64 = body.get("lae_public_key")
        if not isinstance(pk_b64, str) or not pk_b64:
            return jsonify({"error": "lae_public_key required"}), 400
        try:
            raw = b64url_decode(pk_b64)
            if len(raw) != 32:
                raise ValueError("X25519 key must be 32 bytes")
        except Exception as exc:
            return jsonify({"error": f"invalid lae_public_key: {exc}"}), 400
        label = body.get("label", "Local Authenticator")
        lae_key_id = body.get("lae_key_id")
        if not isinstance(label, str) or (lae_key_id is not None and not isinstance(lae_key_id, str)):
            return jsonify({"error": "invalid field types"}), 400
        try:
            inst = db.register_authenticator_instance(
                lae_public_key_b64=pk_b64,
                label=label,
                lae_key_id=lae_key_id,
            )
        except sqlite3.IntegrityError:
            return jsonify({"error": "lae_already_exists"}), 409
        return jsonify({"authenticator": inst}), 201

    @bp.post("/api/lae/<lae_key_id>/status")
    def set_lae_status(lae_key_id: str):
        body = _json_dict()
        status = body.get("key_status")
        if status not in ("active", "rotated", "revoked"):
            return jsonify({"error": "invalid key_status"}), 400
        if not db.set_lae_key_status(lae_key_id, status):
            return jsonify({"error": "not_found"}), 404
        return jsonify({"status": "ok"})

    @bp.get("/api/pairings")
    def list_pairings():
        return jsonify({"pairings": db.list_host_pairings()})

    @bp.post("/api/pairings")
    def create_pairing():
        body = _json_dict()
        cred_id = body.get("credential_id")
        lae_key_id = body.get("lae_key_id")
        host_pk_b64 = body.get("host_public_key")
        host_key_id = body.get("host_key_id")
        nonce_id = body.get("nonce_id")
        pop_sig_b64 = body.get("pop_signature")

        if (
            not isinstance(cred_id, str)
            or not cred_id
            or not isinstance(lae_key_id, str)
            or not lae_key_id
            or not isinstance(host_pk_b64, str)
            or not host_pk_b64
        ):
            return jsonify({"error": "credential_id, lae_key_id, host_public_key required"}), 400
        if host_key_id is not None and not isinstance(host_key_id, str):
            return jsonify({"error": "invalid host_key_id"}), 400
        if not db.get_credential(cred_id) or not db.get_authenticator_instance(lae_key_id):
            return jsonify({"error": "unknown credential or lae_key_id"}), 404

        try:
            pk = public_key_from_raw(b64url_decode(host_pk_b64))
        except Exception as exc:
            return jsonify({"error": f"invalid host_public_key: {exc}"}), 400

        nonce = _consume_pop_nonce(nonce_id if isinstance(nonce_id, str) else None)
        if not nonce or not isinstance(pop_sig_b64, str) or not pop_sig_b64:
            return jsonify({"error": "invalid or expired nonce"}), 400
        try:
            sig = b64url_decode(pop_sig_b64)
        except Exception:
            return jsonify({"error": "invalid pop_signature"}), 400
        msg = f"BTP3-ENROLL-HOST-V1|{nonce}".encode("utf-8")
        if not verify_p256_raw(pk, msg, sig):
            return jsonify({"error": "host proof-of-possession failed"}), 400

        try:
            pairing = db.create_host_pairing(
                credential_id=cred_id,
                lae_key_id=lae_key_id,
                host_public_key_b64=host_pk_b64,
                host_key_id=host_key_id,
            )
        except sqlite3.IntegrityError:
            return jsonify({"error": "pairing_already_exists"}), 409
        return jsonify({"pairing": pairing}), 201

    @bp.post("/api/pairings/<host_key_id>/status")
    def set_pairing_status(host_key_id: str):
        body = _json_dict()
        status = body.get("status")
        if status not in ("active", "revoked"):
            return jsonify({"error": "invalid status"}), 400
        if not db.set_host_pairing_status(host_key_id, status):
            return jsonify({"error": "not_found"}), 404
        resp: dict[str, Any] = {"status": "ok"}
        if status != "active" and hub:
            hub.invalidate_bindings(host_key_id=host_key_id)
        elif status == "active" and hub:
            pairing = db.get_host_pairing(host_key_id)
            probe = hub.probe_connected_devices(timeout_s=3.0)
            cred_id = pairing["credential_id"] if pairing else None
            resp["live_connected"] = bool(cred_id and cred_id in probe["devices"])
            resp["roundtrip_ms"] = probe["roundtrip_ms"]
        return jsonify(resp)

    @bp.post("/api/clients")
    def register_client():
        body = _json_dict()
        cid = body.get("client_id")
        cname = body.get("client_name")
        uris = body.get("redirect_uris")
        if (
            not isinstance(cid, str)
            or not cid
            or not isinstance(cname, str)
            or not cname
            or not isinstance(uris, list)
            or not uris
            or not all(isinstance(u, str) and u for u in uris)
        ):
            return jsonify({"error": "client_id, client_name, redirect_uris required"}), 400
        client = db.upsert_oidc_client(client_id=cid, client_name=cname, redirect_uris=uris)
        return jsonify({"client": client}), 201

    @bp.get("/api/audit")
    def list_audit():
        raw_limit = request.args.get("limit", "50")
        try:
            limit = max(1, min(int(raw_limit), 200))
        except ValueError:
            return jsonify({"error": "invalid limit"}), 400
        return jsonify({"events": db.list_audit_events(limit=limit)})

    @bp.get("/api/logs")
    def get_protocol_logs():
        raw_limit = request.args.get("limit", "200")
        raw_trace_limit = request.args.get("trace_limit", "30")
        try:
            limit = max(1, min(int(raw_limit), 500))
            trace_limit = max(1, min(int(raw_trace_limit), 100))
        except ValueError:
            return jsonify({"error": "invalid limit"}), 400
        kind = request.args.get("kind", "all").strip() or "all"
        stage = request.args.get("stage", "").strip() or None
        layer = request.args.get("layer", "").strip() or None
        outcome = request.args.get("outcome", "").strip() or None
        trace_id = request.args.get("trace_id", "").strip() or None
        search = request.args.get("q", "").strip() or None

        live_state = db.get_live_auth_state()
        live_state["connected_agents"] = hub.active_agent_count() if hub else 0
        traces = db.list_protocol_traces(limit=trace_limit, kind_filter=kind, search=search)
        events = db.list_protocol_events(
            limit=limit,
            trace_id=trace_id,
            stage=stage,
            layer=layer,
            outcome=outcome,
            search=search,
        )
        latest_seq = db.get_latest_protocol_seq()
        return jsonify(
            {
                "live_state": live_state,
                "latest_seq": latest_seq,
                "traces": traces,
                "events": events,
            }
        )

    @bp.post("/api/logs/clear")
    def clear_protocol_logs():
        deleted = db.clear_protocol_logs()
        db.log_audit("PROTOCOL_LOGS_CLEARED", "admin", "success", details={"deleted": deleted})
        return jsonify({"status": "ok", "deleted": deleted})

    return bp
