"""IDP Discovery & WebSocket Agent Hub: correlates browser discovery sessions with authenticated WSS agents."""

from __future__ import annotations

import asyncio
import json
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from btp3_proto.signatures import b64url_decode, b64url_encode, build_ws_proof_message, public_key_from_raw, verify_p256_raw
from btp3_proto.ws_transport import WebSocketConn
from database.db import IDPDatabase


@dataclass
class VerifiedDeviceBinding:
    credential_id: str
    host_key_id: str
    lae_key_id: str
    user_id: str
    display_name: str
    device_label: str
    firmware_version: str
    port: str = ""
    usb_serial: str = ""
    transport: str = "usb"


@dataclass
class AgentSession:
    agent_session_id: str
    conn: WebSocketConn
    loop: asyncio.AbstractEventLoop
    server_nonce: str
    lae_key_id: str | None = None
    verified_bindings: dict[str, VerifiedDeviceBinding] = field(default_factory=dict)
    connected_at: int = field(default_factory=lambda: int(time.time()))

    def send_json(self, msg: dict[str, Any]) -> None:
        text = json.dumps(msg, separators=(",", ":"))
        fut = asyncio.run_coroutine_threadsafe(self.conn.send_text(text), self.loop)
        fut.result(timeout=5.0)


class AgentHub:
    """Thread-safe registry of live Local Authenticator WSS connections."""

    def __init__(self, db: IDPDatabase):
        self.db = db
        self._lock = threading.RLock()
        self._sessions: dict[str, AgentSession] = {}
        self._probe_waiters: dict[str, dict[str, Any]] = {}
        self._enroll_waiters: dict[str, dict[str, Any]] = {}
        self._sync_waiters: dict[str, dict[str, Any]] = {}
        self._port_sessions: dict[str, str] = {}
        self._port_credentials: dict[str, str] = {}

    def active_agent_count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def get_credential_for_port(self, port: str) -> str | None:
        with self._lock:
            return self._port_credentials.get(port)

    def register_connection(self, conn: WebSocketConn, loop: asyncio.AbstractEventLoop) -> AgentSession:
        sid = f"ws_{uuid.uuid4().hex[:20]}"
        nonce = b64url_encode(os.urandom(32))
        sess = AgentSession(agent_session_id=sid, conn=conn, loop=loop, server_nonce=nonce)
        with self._lock:
            self._sessions[sid] = sess
        return sess

    def unregister_connection(self, agent_session_id: str) -> None:
        with self._lock:
            self._sessions.pop(agent_session_id, None)

    def invalidate_bindings(self, *, credential_id: str | None = None, host_key_id: str | None = None) -> None:
        """Immediately evict cached session bindings when a credential or host pairing is revoked."""
        with self._lock:
            for sess in self._sessions.values():
                to_drop = [
                    cid
                    for cid, binding in sess.verified_bindings.items()
                    if (credential_id and cid == credential_id) or (host_key_id and binding.host_key_id == host_key_id)
                ]
                for cid in to_drop:
                    sess.verified_bindings.pop(cid, None)

    def get_session(self, agent_session_id: str) -> AgentSession | None:
        with self._lock:
            return self._sessions.get(agent_session_id)

    def find_session_for_binding(self, credential_id: str, lae_key_id: str, host_key_id: str) -> AgentSession | None:
        with self._lock:
            for sess in self._sessions.values():
                binding = sess.verified_bindings.get(credential_id)
                if binding and binding.lae_key_id == lae_key_id and binding.host_key_id == host_key_id:
                    return sess
        return None

    def request_demo_discovery(self, discovery_session_id: str) -> int:
        """Dev/demo-only helper: ask connected Local Authenticator sessions to run USB discovery."""
        with self._lock:
            sessions = list(self._sessions.values())
        sent = 0
        for sess in sessions:
            msg_id = f"msg_{uuid.uuid4().hex[:16]}"
            msg = {
                "protocol_version": 1,
                "message_type": "START_DISCOVERY",
                "message_id": msg_id,
                "issued_at": int(time.time()),
                "payload": {"discovery_session_id": discovery_session_id},
            }
            try:
                sess.send_json(msg)
                sent += 1
            except Exception:
                continue
        if discovery_session_id:
            self.db.log_protocol_event(
                stage="hardware_scan" if discovery_session_id.startswith("probe_") else "discovery",
                layer="wss",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="TLS 1.3 WSS",
                message_type="START_DISCOVERY",
                summary=f"Dispatched START_DISCOVERY to {sent} connected agent(s)",
                trace_id=discovery_session_id,
                discovery_session_id="" if discovery_session_id.startswith("probe_") else discovery_session_id,
                outcome="ok" if sent > 0 else "warn",
                payload={"agent_count": sent, "discovery_session_id": discovery_session_id},
            )
        return sent

    def connected_credential_snapshot(self) -> dict[str, dict[str, Any]]:
        """Return currently verified, registry-active device bindings across connected agent sessions."""
        out: dict[str, dict[str, Any]] = {}
        with self._lock:
            bindings_copy = [
                (sess.agent_session_id, cid, binding)
                for sess in self._sessions.values()
                for cid, binding in sess.verified_bindings.items()
            ]
        for agent_session_id, cid, binding in bindings_copy:
            cred = self.db.get_credential(cid)
            if not cred or cred["status"] != "active":
                continue
            user = self.db.get_user(cred["user_id"])
            if not user or user["status"] != "active":
                continue
            pairing = self.db.get_host_pairing(binding.host_key_id)
            if (
                not pairing
                or pairing["status"] != "active"
                or pairing["credential_id"] != cid
                or pairing["lae_key_id"] != binding.lae_key_id
            ):
                continue
            lae = self.db.get_authenticator_instance(binding.lae_key_id)
            if not lae or lae["key_status"] != "active":
                continue
            out[cid] = {
                "agent_session_id": agent_session_id,
                "host_key_id": binding.host_key_id,
                "lae_key_id": binding.lae_key_id,
                "firmware_version": binding.firmware_version,
                "port": binding.port,
                "usb_serial": binding.usb_serial,
            }
        return out

    def bind_verified_device(
        self,
        agent_session_id: str,
        binding: VerifiedDeviceBinding,
    ) -> None:
        with self._lock:
            sess = self._sessions.get(agent_session_id)
            if sess is not None:
                sess.verified_bindings[binding.credential_id] = binding
                if binding.port:
                    self._port_sessions[binding.port] = agent_session_id

    def enroll_device_on_port(
        self,
        *,
        port: str,
        credential_id: str,
        enrollment_nonce: str,
        idp_signing_kid: str,
        idp_public_key_raw_b64: str,
        force: bool = True,
        locked_credential_ids: list[str] | None = None,
        timeout_s: float = 12.0,
    ) -> dict[str, Any]:
        """Dispatch ENROLL_USB_DEVICE over WSS to the agent owning `port` and await ENROLL_USB_RESULT."""
        with self._lock:
            sid = self._port_sessions.get(port)
            sess = self._sessions.get(sid) if sid else None
            if sess is None:
                for candidate in self._sessions.values():
                    if candidate.lae_key_id:
                        sess = candidate
                        break
                if sess is None and self._sessions:
                    sess = next(iter(self._sessions.values()))
        if sess is None:
            raise RuntimeError("No connected Local Authenticator WSS agent")

        request_id = f"enr_{uuid.uuid4().hex[:16]}"
        ev = threading.Event()
        waiter: dict[str, Any] = {"event": ev, "result": None, "agent_session_id": sess.agent_session_id}
        with self._lock:
            self._enroll_waiters[request_id] = waiter
        try:
            msg = {
                "protocol_version": 1,
                "message_type": "ENROLL_USB_DEVICE",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "request_id": request_id,
                    "port": port,
                    "credential_id": credential_id,
                    "enrollment_nonce": enrollment_nonce,
                    "idp_signing_kid": idp_signing_kid,
                    "idp_public_key_raw_b64": idp_public_key_raw_b64,
                    "force": force,
                    "locked_credential_ids": list(locked_credential_ids or []),
                },
            }
            self.db.log_protocol_event(
                stage="enrollment",
                layer="wss",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="TLS 1.3 WSS",
                message_type="ENROLL_USB_DEVICE",
                summary=f"Dispatched enrollment + PUF key generation for {credential_id} on {port}",
                trace_id=request_id,
                credential_id=credential_id,
                outcome="ok",
                payload={"request_id": request_id, "port": port, "idp_signing_kid": idp_signing_kid, "enrollment_nonce": enrollment_nonce},
            )
            sess.send_json(msg)
            if not ev.wait(timeout=timeout_s):
                raise RuntimeError(f"Timed out waiting for ESP32 enrollment response on {port}")
            res = waiter["result"] or {}
            res["agent_session_id"] = sess.agent_session_id
            if res.get("status") == "ok" and res.get("credential_id"):
                with self._lock:
                    self._port_credentials[port] = str(res["credential_id"])
            self.db.log_protocol_event(
                stage="enrollment",
                layer="wss",
                source_component="Local Authenticator",
                target_component="IDP Server",
                channel="TLS 1.3 WSS",
                message_type="ENROLL_USB_RESULT",
                summary=f"Enrollment result for {credential_id} on {port}: {res.get('status', 'unknown')}",
                trace_id=request_id,
                credential_id=credential_id,
                outcome="ok" if res.get("status") == "ok" else "error",
                payload={
                    "request_id": request_id,
                    "port": port,
                    "status": res.get("status"),
                    "host_key_id": res.get("host_key_id", ""),
                    "sram_ones_pct": res.get("sram_ones_pct"),
                    "chip_model": res.get("chip_model", ""),
                    "error": res.get("error", ""),
                },
            )
            return res
        finally:
            with self._lock:
                self._enroll_waiters.pop(request_id, None)

    def sync_idp_key_to_agents(
        self,
        *,
        idp_signing_kid: str,
        idp_public_key_raw_b64: str,
        sync_devices: bool = True,
        timeout_s: float = 4.0,
    ) -> dict[str, Any]:
        """Broadcast active IDP challenge signing public key to connected LA agents and ESP32s."""
        t0 = time.monotonic()
        with self._lock:
            sessions = list(self._sessions.values())
        if not sessions:
            return {
                "agent_count": 0,
                "responded": 0,
                "pinned_agents": 0,
                "synced_ports": [],
                "failed_ports": [],
                "roundtrip_ms": 0,
            }
        request_id = f"sync_{uuid.uuid4().hex[:16]}"
        ev = threading.Event()
        waiter: dict[str, Any] = {
            "event": ev,
            "expected": len(sessions),
            "responded": 0,
            "pinned_agents": 0,
            "synced_ports": [],
            "failed_ports": [],
        }
        with self._lock:
            self._sync_waiters[request_id] = waiter
        try:
            sent = 0
            for sess in sessions:
                msg = {
                    "protocol_version": 1,
                    "message_type": "SYNC_IDP_KEY",
                    "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                    "issued_at": int(time.time()),
                    "payload": {
                        "request_id": request_id,
                        "idp_signing_kid": idp_signing_kid,
                        "idp_public_key_raw_b64": idp_public_key_raw_b64,
                        "sync_devices": sync_devices,
                    },
                }
                try:
                    sess.send_json(msg)
                    sent += 1
                except Exception:
                    continue
            self.db.log_protocol_event(
                stage="key_rotation",
                layer="wss",
                source_component="IDP Server",
                target_component="Local Authenticator",
                channel="TLS 1.3 WSS",
                message_type="SYNC_IDP_KEY",
                summary=f"Broadcasted active IDP key {idp_signing_kid} to {sent} agent(s)",
                trace_id=request_id,
                outcome="ok" if sent > 0 else "warn",
                payload={"request_id": request_id, "idp_signing_kid": idp_signing_kid, "sync_devices": sync_devices, "agent_count": sent},
            )
            if sent > 0:
                with self._lock:
                    waiter["expected"] = sent
                ev.wait(timeout=timeout_s)
            with self._lock:
                sync_out = {
                    "agent_count": sent,
                    "responded": waiter["responded"],
                    "pinned_agents": waiter["pinned_agents"],
                    "synced_ports": list(waiter["synced_ports"]),
                    "failed_ports": list(waiter["failed_ports"]),
                    "roundtrip_ms": int((time.monotonic() - t0) * 1000),
                }
            self.db.log_protocol_event(
                stage="key_rotation",
                layer="wss",
                source_component="Local Authenticator",
                target_component="IDP Server",
                channel="TLS 1.3 WSS",
                message_type="SYNC_IDP_KEY_RESULT",
                summary=(
                    f"Key sync {idp_signing_kid}: {sync_out['pinned_agents']} agent(s) pinned, "
                    f"{len(sync_out['synced_ports'])} ESP32(s) updated"
                ),
                trace_id=request_id,
                outcome="ok" if not sync_out["failed_ports"] else "warn",
                duration_ms=float(sync_out["roundtrip_ms"]),
                payload=sync_out,
            )
            return sync_out
        finally:
            with self._lock:
                self._sync_waiters.pop(request_id, None)

    def process_sync_idp_key_result(self, sess: AgentSession, msg: dict[str, Any]) -> None:
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            return
        req_id = payload.get("request_id")
        if not isinstance(req_id, str) or not req_id:
            return
        with self._lock:
            waiter = self._sync_waiters.get(req_id)
            if waiter is None:
                return
            waiter["responded"] += 1
            if payload.get("pinned_in_la"):
                waiter["pinned_agents"] += 1
            for item in payload.get("synced_ports") or []:
                if isinstance(item, dict):
                    waiter["synced_ports"].append(item)
            for item in payload.get("failed_ports") or []:
                if isinstance(item, dict):
                    waiter["failed_ports"].append(item)
            if waiter["responded"] >= waiter["expected"]:
                waiter["event"].set()

    def process_enroll_result(self, sess: AgentSession, msg: dict[str, Any]) -> None:
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            return
        req_id = payload.get("request_id")
        if not isinstance(req_id, str) or not req_id:
            return
        with self._lock:
            waiter = self._enroll_waiters.get(req_id)
            if waiter is not None:
                waiter["result"] = dict(payload)
                waiter["event"].set()

    def probe_connected_devices(self, timeout_s: float = 3.5) -> dict[str, Any]:
        """Dispatch START_DISCOVERY over WSS to connected agents and wait for live USB/PTY proofs."""
        t0 = time.monotonic()
        with self._lock:
            sessions = list(self._sessions.values())
        if not sessions:
            return {"agent_count": 0, "devices": {}, "scanned_devices": [], "unresponsive_ports": [], "roundtrip_ms": 0}

        probe_id = f"probe_{uuid.uuid4().hex[:16]}"
        ev = threading.Event()
        waiter: dict[str, Any] = {
            "event": ev,
            "expected": len(sessions),
            "reported": 0,
            "devices": {},
            "scanned_devices": [],
            "unresponsive_ports": [],
        }
        with self._lock:
            self._probe_waiters[probe_id] = waiter
        try:
            sent = 0
            for sess in sessions:
                msg = {
                    "protocol_version": 1,
                    "message_type": "START_DISCOVERY",
                    "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                    "issued_at": int(time.time()),
                    "payload": {"discovery_session_id": probe_id},
                }
                try:
                    sess.send_json(msg)
                    sent += 1
                except Exception:
                    continue
            if sent > 0:
                with self._lock:
                    waiter["expected"] = sent
                ev.wait(timeout=timeout_s)
            with self._lock:
                devices = dict(waiter["devices"])
                scanned = list(waiter["scanned_devices"])
                unresponsive = list(waiter["unresponsive_ports"])
            return {
                "agent_count": sent,
                "devices": devices,
                "scanned_devices": scanned,
                "unresponsive_ports": unresponsive,
                "roundtrip_ms": int((time.monotonic() - t0) * 1000),
            }
        finally:
            with self._lock:
                self._probe_waiters.pop(probe_id, None)

    def process_discovery_report(self, sess: AgentSession, msg: dict[str, Any]) -> dict[str, Any]:
        """Verify host proof-of-possession for each reported candidate and bind to session & discovery_session_id."""
        payload = msg.get("payload", {})
        dsid = payload.get("discovery_session_id")
        lae_key_id = payload.get("lae_key_id")
        candidates = payload.get("candidates", [])

        if not lae_key_id or not isinstance(candidates, list):
            self.db.log_audit("DISCOVERY_REPORT_INVALID", "agent", "failure", actor_id=sess.agent_session_id)
            return {"status": "error", "error": "invalid_discovery_report"}

        lae = self.db.get_authenticator_instance(lae_key_id)
        if not lae or lae["key_status"] != "active":
            self.db.log_audit("DISCOVERY_LAE_REJECTED", "agent", "failure", actor_id=lae_key_id)
            return {"status": "error", "error": "inactive_or_unknown_lae"}

        sess.lae_key_id = lae_key_id
        verified_choices: list[dict[str, Any]] = []
        new_bindings: dict[str, VerifiedDeviceBinding] = {}

        for cand in candidates:
            cred_id = cand.get("credential_id")
            host_key_id = cand.get("host_key_id")
            proof_b64 = cand.get("proof_signature")
            fw_ver = str(cand.get("firmware_version", "0.1.0"))
            if not cred_id or not host_key_id or not proof_b64:
                continue

            pairing = self.db.get_host_pairing(host_key_id)
            if not pairing or pairing["status"] != "active":
                self.db.log_audit("DISCOVERY_PAIRING_REJECTED", "agent", "failure", target_id=host_key_id)
                continue
            if pairing["credential_id"] != cred_id or pairing["lae_key_id"] != lae_key_id:
                self.db.log_audit("DISCOVERY_PAIRING_MISMATCH", "agent", "failure", target_id=host_key_id)
                continue

            cred = self.db.get_credential(cred_id)
            if not cred or cred["status"] != "active":
                self.db.log_audit("DISCOVERY_CREDENTIAL_INACTIVE", "agent", "failure", target_id=cred_id)
                continue

            user = self.db.get_user(cred["user_id"])
            if not user or user["status"] != "active":
                self.db.log_audit("DISCOVERY_USER_INACTIVE", "agent", "failure", target_id=cred["user_id"])
                continue

            try:
                host_pk = public_key_from_raw(b64url_decode(pairing["host_public_key"]))
                proof_sig = b64url_decode(proof_b64)
            except Exception:
                continue

            proof_msg = build_ws_proof_message(sess.server_nonce, cred_id, host_key_id, lae_key_id)
            if not verify_p256_raw(host_pk, proof_msg, proof_sig):
                self.db.log_audit(
                    "DISCOVERY_PROOF_INVALID",
                    "agent",
                    "failure",
                    actor_id=lae_key_id,
                    target_id=cred_id,
                )
                continue

            port_val = str(cand.get("port") or "")
            usb_serial_val = str(cand.get("usb_serial") or "")
            transport_val = str(
                cand.get("transport")
                or ("virtual" if (port_val.startswith("/dev/ttys") or port_val.startswith("/dev/pts/")) else "usb")
            )
            binding = VerifiedDeviceBinding(
                credential_id=cred_id,
                host_key_id=host_key_id,
                lae_key_id=lae_key_id,
                user_id=user["user_id"],
                display_name=user["display_name"],
                device_label=cred["device_label"],
                firmware_version=fw_ver,
                port=port_val,
                usb_serial=usb_serial_val,
                transport=transport_val,
            )
            new_bindings[cred_id] = binding

            # Opaque per-session choice_id prevents leaking raw credential_id/user_id to browser UI
            choice_id = f"ch_{uuid.uuid4().hex[:16]}"
            verified_choices.append(
                {
                    "choice_id": choice_id,
                    "display_name": user["display_name"],
                    "device_label": cred["device_label"],
                    "host_label": lae["label"],
                    "firmware_version": fw_ver,
                    "port": port_val,
                    "usb_serial": usb_serial_val,
                    "transport": transport_val,
                    # Internal fields kept server-side; stripped before sending to browser
                    "_credential_id": cred_id,
                    "_host_key_id": host_key_id,
                    "_lae_key_id": lae_key_id,
                    "_user_id": user["user_id"],
                }
            )

        with self._lock:
            # Replace cached live bindings for this agent session with actual current USB scan
            sess.verified_bindings = new_bindings

        raw_scanned = payload.get("scanned_devices")
        scanned_devices = [d for d in raw_scanned if isinstance(d, dict)] if isinstance(raw_scanned, list) else []
        raw_unresp = payload.get("unresponsive_ports")
        unresponsive_ports = [d for d in raw_unresp if isinstance(d, dict)] if isinstance(raw_unresp, list) else []
        raw_scanned_count = payload.get("scanned_count")
        scanned_count = raw_scanned_count if isinstance(raw_scanned_count, int) else len(candidates)

        with self._lock:
            for d in scanned_devices:
                p = d.get("port")
                if isinstance(p, str) and p:
                    self._port_sessions[p] = sess.agent_session_id
                    d.setdefault("agent_session_id", sess.agent_session_id)
                    d.setdefault("lae_key_id", lae_key_id)
                    rep_cid = str(d.get("reported_credential_id") or "")
                    if rep_cid:
                        self._port_credentials[p] = rep_cid
            for v in verified_choices:
                p = v.get("port")
                if isinstance(p, str) and p:
                    self._port_sessions[p] = sess.agent_session_id
                    self._port_credentials[p] = str(v["_credential_id"])

        if isinstance(dsid, str) and dsid.startswith("probe_"):
            with self._lock:
                waiter = self._probe_waiters.get(dsid)
                if waiter is not None:
                    for v in verified_choices:
                        waiter["devices"][v["_credential_id"]] = {
                            "credential_id": v["_credential_id"],
                            "host_key_id": v["_host_key_id"],
                            "lae_key_id": v["_lae_key_id"],
                            "firmware_version": v["firmware_version"],
                            "device_label": v["device_label"],
                            "port": v.get("port", ""),
                            "usb_serial": v.get("usb_serial", ""),
                        }
                    if scanned_devices:
                        waiter["scanned_devices"].extend(scanned_devices)
                    if unresponsive_ports:
                        waiter["unresponsive_ports"].extend(unresponsive_ports)
                    waiter["reported"] += 1
                    if waiter["reported"] >= waiter["expected"]:
                        waiter["event"].set()
            return {
                "status": "ok",
                "discovery_session_id": dsid,
                "verified_count": len(verified_choices),
            }

        if dsid:
            ds = self.db.get_discovery_session(dsid)
            if ds and ds["status"] in ("pending", "discovered") and int(time.time()) <= ds["expires_at"]:
                # Do not let an empty report from a different agent overwrite already-verified choices
                if verified_choices or ds["status"] == "pending" or ds.get("agent_session_id") == sess.agent_session_id:
                    empty_msg = ""
                    if not verified_choices:
                        if scanned_count == 0 and unresponsive_ports:
                            ports_desc = ", ".join(
                                f"{u.get('port', 'USB')} ({u.get('usb_description') or 'USB-UART'})"
                                for u in unresponsive_ports
                            )
                            empty_msg = (
                                f"No device found: detected USB-serial port {ports_desc}, "
                                "but BTP3 firmware did not respond (flash BTP3 esp32-authenticator firmware or close any serial monitor)."
                            )
                        elif scanned_count == 0:
                            empty_msg = "No device found. Connect your ESP32 via USB and click Discover Hardware Keys."
                        elif len(candidates) == 0:
                            ports_desc = ", ".join(str(d.get("port") or "USB") for d in scanned_devices) or "USB"
                            empty_msg = (
                                f"No device found for sign-in (detected unprovisioned or unpaired ESP32 on {ports_desc})."
                            )
                        else:
                            empty_msg = (
                                "No device found (connected ESP32 credential or host pairing is revoked/inactive)."
                            )
                    self.db.update_discovery_session(
                        dsid,
                        agent_session_id=sess.agent_session_id,
                        choices=verified_choices,
                        status="discovered",
                        error_message=empty_msg,
                    )
                self.db.log_audit(
                    "DISCOVERY_COMPLETED",
                    "agent",
                    "success" if verified_choices else "empty",
                    actor_id=lae_key_id,
                    target_id=dsid,
                    details={
                        "verified_count": len(verified_choices),
                        "scanned_count": scanned_count,
                        "unresponsive_count": len(unresponsive_ports),
                    },
                )

            self.db.log_protocol_event(
                stage="discovery",
                layer="wss",
                source_component="Local Authenticator",
                target_component="IDP Server",
                channel="TLS 1.3 WSS + Host PoP",
                message_type="DISCOVERY_PROOF",
                summary=(
                    f"Verified {len(verified_choices)} hardware choice(s) from LA ({lae_key_id}); "
                    "issued opaque choice_id(s) for browser"
                ),
                trace_id=str(dsid),
                discovery_session_id=str(dsid),
                credential_id=verified_choices[0]["_credential_id"] if len(verified_choices) == 1 else "",
                outcome="ok" if verified_choices else "warn",
                payload={
                    "lae_key_id": lae_key_id,
                    "agent_session_id": sess.agent_session_id,
                    "candidate_count": len(candidates),
                    "verified_count": len(verified_choices),
                    "scanned_count": scanned_count,
                    "unresponsive_ports": unresponsive_ports,
                    "browser_safe_choices": self.sanitize_choices_for_browser(verified_choices),
                    "verified_bindings": [
                        {
                            "choice_id": v["choice_id"],
                            "credential_id": v["_credential_id"],
                            "host_key_id": v["_host_key_id"],
                            "port": v.get("port", ""),
                            "transport": v.get("transport", "usb"),
                        }
                        for v in verified_choices
                    ],
                },
            )

        return {
            "status": "ok",
            "discovery_session_id": dsid,
            "verified_count": len(verified_choices),
        }

    def process_trace_events(self, sess: AgentSession, msg: dict[str, Any]) -> int:
        """Persist non-secret LA + ESP32 UART trace events sent over outbound WSS."""
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            return 0
        raw_events = payload.get("events")
        if not isinstance(raw_events, list):
            return 0
        count = 0
        for ev in raw_events[:50]:
            if not isinstance(ev, dict):
                continue
            ev_payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
            if sess.agent_session_id and "agent_session_id" not in ev_payload:
                ev_payload = {**ev_payload, "agent_session_id": sess.agent_session_id}
            self.db.log_protocol_event(
                stage=str(ev.get("stage") or "agent"),
                layer=str(ev.get("layer") or "agent"),
                source_component=str(ev.get("source_component") or "Local Authenticator"),
                target_component=str(ev.get("target_component") or "ESP32 Hardware"),
                channel=str(ev.get("channel") or "Local Agent"),
                message_type=str(ev.get("message_type") or "AGENT_EVENT"),
                summary=str(ev.get("summary") or ""),
                trace_id=str(ev.get("trace_id") or ""),
                discovery_session_id=str(ev.get("discovery_session_id") or ""),
                transaction_id=str(ev.get("transaction_id") or ""),
                credential_id=str(ev.get("credential_id") or ""),
                outcome=str(ev.get("outcome") or "ok"),
                duration_ms=ev.get("duration_ms"),
                payload=ev_payload,
                created_at_ns=ev.get("created_at_ns"),
                timestamp_iso=ev.get("timestamp_iso"),
                log_id=ev.get("log_id"),
            )
            count += 1
        return count

    @staticmethod
    def sanitize_choices_for_browser(choices: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Strip raw credential_id, user_id, host_key_id, lae_key_id before returning to IDP web UI."""
        return [
            {
                "choice_id": c["choice_id"],
                "display_name": c["display_name"],
                "device_label": c["device_label"],
                "host_label": c.get("host_label", "Local Authenticator"),
                "firmware_version": c.get("firmware_version", "0.1.0"),
                "port": c.get("port", ""),
                "usb_serial": c.get("usb_serial", ""),
                "transport": c.get("transport", "usb"),
            }
            for c in choices
        ]
