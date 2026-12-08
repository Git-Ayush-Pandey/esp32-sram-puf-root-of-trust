"""Local Authenticator outbound WSS (TLS 1.3) client and end-to-end challenge handler."""

from __future__ import annotations

import asyncio
import hashlib
import json
import threading
import time
import uuid
from typing import Any, Callable

from la_config import LAConfig
from la_logging import get_logger
from btp3_proto import cbor
from btp3_proto.signatures import b64url_decode, b64url_encode, public_key_from_raw
from btp3_proto.trace import build_trace_event
from btp3_proto.ws_transport import WebSocketConn, connect_wss
from crypto.hpke_client import open_challenge_package
from crypto.key_store import KeyStore
from crypto.signature import sign_discovery_proof, sign_host_enrollment_proof, verify_and_sign_challenge
from device_protocol.esp32_client import (
    DiscoveredESP32,
    ESP32Client,
    ESP32DeviceError,
    SerialTransport,
    open_serial_transport,
)
from discovery.esp32_probe import discover_esp32_devices
from discovery.registry_cache import RegistryCache
from idp_client.message_schemas import validate_idp_ws_message
from idp_client.oidc_session import OIDCSessionTracker

logger = get_logger("btp3.la.ws")


class LocalAuthenticatorAgent:
    """Maintains outbound WSS/TLS 1.3 connection to IDP and orchestrates discovery + USB auth."""

    def __init__(
        self,
        config: LAConfig,
        keystore: KeyStore,
        *,
        transport_factory: Callable[[str, int, float], SerialTransport] = open_serial_transport,
        virtual_ports_provider: Callable[[], list[str]] | None = None,
    ):
        self.config = config
        self.keystore = keystore
        self.transport_factory = transport_factory
        self.virtual_ports_provider = virtual_ports_provider
        self.cache = RegistryCache()
        self.sessions = OIDCSessionTracker()

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._connected_event = threading.Event()
        self._conn: WebSocketConn | None = None
        self._server_nonce: str | None = None
        self._last_auth_result: dict[str, Any] | None = None
        self._auth_event = threading.Event()
        self._last_scanned_devices: list[DiscoveredESP32] = []
        self._last_unresponsive_ports: list[dict[str, Any]] = []

    def start_background(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def wait_connected(self, timeout: float = 5.0) -> bool:
        return self._connected_event.wait(timeout=timeout)

    def stop(self) -> None:
        self._stop_event.set()
        loop = self._loop
        if loop and not loop.is_closed() and loop.is_running():
            def _cancel_all():
                for task in asyncio.all_tasks(loop):
                    task.cancel()

            try:
                loop.call_soon_threadsafe(_cancel_all)
            except RuntimeError:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    async def _send_trace_events(self, events: list[dict[str, Any]]) -> None:
        if not self._conn or not events:
            return
        try:
            msg = {
                "protocol_version": 1,
                "message_type": "TRACE_EVENTS",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {"events": events},
            }
            await self._conn.send_text(json.dumps(msg, separators=(",", ":")))
        except Exception:
            pass

    def run_discovery_sync(self, discovery_session_id: str | None = None, timeout: float = 8.0) -> dict[str, Any]:
        """Discover connected ESP32 devices and send signed DISCOVERY_PROOF over WSS."""
        if discovery_session_id:
            self.sessions.set_discovery_session(discovery_session_id)
        eff_dsid = discovery_session_id or self.sessions.get_discovery_session() or ""
        trace_batch: list[dict[str, Any]] = []
        trace_ctx = {
            "trace_id": eff_dsid,
            "discovery_session_id": eff_dsid,
            "stage": "hardware_scan" if eff_dsid.startswith("probe_") else "discovery",
        }
        unresponsive: list[dict[str, Any]] = []
        if getattr(self.config, "disable_serial_scan", False):
            devices = []
        else:
            extra_ports = self.virtual_ports_provider() if self.virtual_ports_provider else None
            devices = discover_esp32_devices(
                self.config.explicit_serial_ports,
                extra_ports=extra_ports,
                baudrate=self.config.serial_baudrate,
                timeout=self.config.serial_timeout,
                transport_factory=self.transport_factory,
                diagnostics=unresponsive,
                trace_callback=trace_batch.append,
                trace_context=trace_ctx,
            )
        self._last_scanned_devices = devices
        self._last_unresponsive_ports = unresponsive
        self.cache.update(devices)

        if not self.wait_connected(timeout=timeout):
            return {"status": "error", "count": len(devices), "message": "Not connected to IDP WSS"}
        assert self._loop is not None

        async def _flush_and_send() -> int:
            await self._send_trace_events(trace_batch)
            return await self._send_discovery_proof(eff_dsid or None)

        fut = asyncio.run_coroutine_threadsafe(_flush_and_send(), self._loop)
        try:
            sent = fut.result(timeout=timeout)
        except Exception as exc:
            return {"status": "error", "count": len(devices), "message": f"Discovery report failed: {exc}"}
        return {
            "status": "devices_found" if sent > 0 else "no_paired_devices",
            "count": sent,
            "unresponsive_ports": unresponsive,
        }

    async def _send_discovery_proof(self, discovery_session_id: str | None) -> int:
        if not self._conn or not self._server_nonce:
            return 0
        lae_key_id = self.keystore.get_lae_key_id()
        if not lae_key_id:
            return 0

        devices = self.cache.all_devices()
        scanned_devices = list(getattr(self, "_last_scanned_devices", devices))
        unresponsive_ports = list(getattr(self, "_last_unresponsive_ports", []))
        candidates = []
        for dev in devices:
            if not self.keystore.get_host_key_record(dev.credential_id):
                continue
            host_key_id, sig = sign_discovery_proof(
                self.keystore,
                server_nonce=self._server_nonce,
                credential_id=dev.credential_id,
                lae_key_id=lae_key_id,
            )
            transport_kind = "virtual" if (dev.port.startswith("/dev/ttys") or dev.port.startswith("/dev/pts/")) else "usb"
            candidates.append(
                {
                    "credential_id": dev.credential_id,
                    "host_key_id": host_key_id,
                    "firmware_version": dev.firmware_version,
                    "port": dev.port,
                    "transport": transport_kind,
                    "usb_serial": dev.usb_serial,
                    "proof_signature": b64url_encode(sig),
                }
            )

        is_probe = isinstance(discovery_session_id, str) and discovery_session_id.startswith("probe_")
        scanned_payload = []
        for d in scanned_devices:
            transport_kind = "virtual" if (d.port.startswith("/dev/ttys") or d.port.startswith("/dev/pts/")) else "usb"
            item: dict[str, Any] = {
                "port": d.port,
                "transport": transport_kind,
                "firmware_version": d.firmware_version,
                "paired": bool(self.keystore.get_host_key_record(d.credential_id)),
                "provisioned": d.credential_id != "cred_esp32_unprovisioned",
                "usb_serial": d.usb_serial,
                "usb_description": d.usb_description,
            }
            if is_probe:
                item["reported_credential_id"] = d.credential_id
            scanned_payload.append(item)

        msg = {
            "protocol_version": 1,
            "message_type": "DISCOVERY_PROOF",
            "message_id": f"msg_{uuid.uuid4().hex[:16]}",
            "issued_at": int(time.time()),
            "payload": {
                "discovery_session_id": discovery_session_id,
                "lae_key_id": lae_key_id,
                "candidates": candidates,
                "scanned_count": len(scanned_devices),
                "scanned_devices": scanned_payload,
                "unresponsive_ports": unresponsive_ports,
            },
        }
        await self._conn.send_text(json.dumps(msg, separators=(",", ":")))
        return len(candidates)

    def _process_enroll_usb_sync(self, msg: dict[str, Any]) -> dict[str, Any]:
        resp, _ = self._process_enroll_usb_with_trace_sync(msg)
        return resp

    def _process_enroll_usb_with_trace_sync(self, msg: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        request_id = str(payload.get("request_id") or "")
        port = str(payload.get("port") or "")
        cred_id = str(payload.get("credential_id") or "")
        nonce = str(payload.get("enrollment_nonce") or "")
        idp_kid = str(payload.get("idp_signing_kid") or "")
        idp_pk_b64 = str(payload.get("idp_public_key_raw_b64") or "")
        force = bool(payload.get("force", True))
        trace_batch: list[dict[str, Any]] = []
        trace_ctx = {
            "trace_id": request_id,
            "credential_id": cred_id,
            "stage": "enrollment",
        }

        try:
            if not request_id or not port or not cred_id or not nonce or not idp_kid or not idp_pk_b64:
                raise ValueError("Missing required ENROLL_USB_DEVICE fields")
            lae_key_id = self.keystore.get_lae_key_id()
            if not lae_key_id:
                raise RuntimeError("Local Authenticator keystore missing lae_key_id")

            idp_pk_raw = b64url_decode(idp_pk_b64)
            idp_pk = public_key_from_raw(idp_pk_raw)
            self.keystore.pin_idp_public_key(idp_kid, idp_pk)

            client = ESP32Client(
                port,
                baudrate=self.config.serial_baudrate,
                timeout=self.config.serial_timeout,
                transport_factory=self.transport_factory,
                trace_callback=trace_batch.append,
                trace_context=trace_ctx,
            )
            hw_info = client.get_info()
            old_disc = client.discover()
            locked_ids = {
                str(cid) for cid in (payload.get("locked_credential_ids") or []) if isinstance(cid, str) and cid
            }
            if old_disc.credential_id != "cred_esp32_unprovisioned" and old_disc.credential_id in locked_ids:
                trace_batch.append(
                    build_trace_event(
                        stage="enrollment",
                        layer="agent",
                        source_component="Local Authenticator",
                        target_component="IDP Server",
                        channel="Identity Lock Guard",
                        message_type="ENROLL_LOCK_REJECTED",
                        summary=f"Blocked rename of locked ESP32 '{old_disc.credential_id}' on {port}",
                        trace_id=request_id,
                        credential_id=old_disc.credential_id,
                        outcome="error",
                        payload={"port": port, "existing_credential_id": old_disc.credential_id, "requested_credential_id": cred_id},
                    )
                )
                return {
                    "protocol_version": 1,
                    "message_type": "ENROLL_USB_RESULT",
                    "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                    "issued_at": int(time.time()),
                    "payload": {
                        "request_id": request_id,
                        "status": "error",
                        "error": "registered_device_locked",
                        "existing_credential_id": old_disc.credential_id,
                        "message": (
                            f"ESP32 on {port} is already registered ({old_disc.credential_id}). "
                            "Registered ESP32s cannot be renamed; delete the registration first."
                        ),
                    },
                }, trace_batch
            old_status = client.get_status()
            if old_status.get("paired") and old_status.get("host_key_id"):
                try:
                    client.revoke_pairing(str(old_status["host_key_id"]))
                except ESP32DeviceError:
                    pass

            need_force = force or (old_disc.credential_id != "cred_esp32_unprovisioned")
            enr = client.enroll_device(
                credential_id=cred_id,
                enrollment_nonce=nonce,
                force=need_force,
            )
            self.keystore.create_host_key_for_credential(cred_id)
            host_kid, host_pub_raw, host_pop_sig = sign_host_enrollment_proof(
                self.keystore,
                credential_id=cred_id,
                enrollment_nonce=nonce,
            )
            client.pair_host(
                host_key_id=host_kid,
                host_public_key_raw=host_pub_raw,
                idp_public_key_raw=idp_pk_raw,
                idp_kid=idp_kid,
            )

            updated_dev = DiscoveredESP32(
                port=port,
                credential_id=cred_id,
                protocol_version=int(hw_info.get("protocol_version", 1)),
                firmware_version=str(hw_info.get("firmware_version", "0.1.0")),
                capabilities=list(old_disc.capabilities),
                usb_serial=old_disc.usb_serial,
                usb_description=old_disc.usb_description,
            )
            self.cache.upsert_by_port(updated_dev)
            prev_scanned = [
                d for d in getattr(self, "_last_scanned_devices", []) if d.port != port
            ]
            prev_scanned.append(updated_dev)
            self._last_scanned_devices = prev_scanned
            self._last_unresponsive_ports = [
                u for u in getattr(self, "_last_unresponsive_ports", []) if u.get("port") != port
            ]

            return {
                "protocol_version": 1,
                "message_type": "ENROLL_USB_RESULT",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "request_id": request_id,
                    "status": "ok",
                    "port": port,
                    "transport": "virtual" if (port.startswith("/dev/ttys") or port.startswith("/dev/pts/")) else "usb",
                    "lae_key_id": lae_key_id,
                    "credential_id": cred_id,
                    "old_credential_id": old_disc.credential_id,
                    "device_public_key_b64": b64url_encode(enr["device_public_key_raw"]),
                    "pop_signature_b64": b64url_encode(enr["pop_signature"]),
                    "host_key_id": host_kid,
                    "host_public_key_b64": b64url_encode(host_pub_raw),
                    "host_pop_signature_b64": b64url_encode(host_pop_sig),
                    "chip_model": str(hw_info.get("chip_model", "ESP32")),
                    "firmware_version": str(hw_info.get("firmware_version", "0.1.0")),
                    "usb_serial": str(old_disc.usb_serial or ""),
                    "sram_ones_pct": int(enr.get("sram_ones_pct", 50)),
                    "key_version": int(enr.get("key_version", 1)),
                },
            }, trace_batch
        except Exception as exc:
            logger.error("USB PUF enrollment failed on %s: %s", port, exc)
            return {
                "protocol_version": 1,
                "message_type": "ENROLL_USB_RESULT",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "request_id": request_id,
                    "status": "error",
                    "port": port,
                    "error": str(exc),
                },
            }, trace_batch

    def _process_sync_idp_key_sync(self, msg: dict[str, Any]) -> dict[str, Any]:
        resp, _ = self._process_sync_idp_key_with_trace_sync(msg)
        return resp

    def _process_sync_idp_key_with_trace_sync(self, msg: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        request_id = str(payload.get("request_id") or "")
        idp_kid = str(payload.get("idp_signing_kid") or "")
        idp_pk_b64 = str(payload.get("idp_public_key_raw_b64") or "")
        sync_devices = bool(payload.get("sync_devices", True))
        trace_batch: list[dict[str, Any]] = []
        trace_ctx = {"trace_id": request_id, "stage": "key_rotation"}

        synced_ports: list[dict[str, str]] = []
        failed_ports: list[dict[str, str]] = []
        try:
            if not request_id or not idp_kid or not idp_pk_b64:
                raise ValueError("Missing required SYNC_IDP_KEY fields")
            idp_pk_raw = b64url_decode(idp_pk_b64)
            idp_pk = public_key_from_raw(idp_pk_raw)
            self.keystore.pin_idp_public_key(idp_kid, idp_pk)
            trace_batch.append(
                build_trace_event(
                    stage="key_rotation",
                    layer="agent",
                    source_component="IDP Server",
                    target_component="Local Authenticator",
                    channel="TLS 1.3 WSS",
                    message_type="SYNC_IDP_KEY_PINNED",
                    summary=f"Local Authenticator pinned new IDP challenge key {idp_kid}",
                    trace_id=request_id,
                    outcome="ok",
                    payload={"idp_signing_kid": idp_kid, "lae_key_id": self.keystore.get_lae_key_id() or "", "sync_devices": sync_devices},
                )
            )

            if sync_devices:
                seen_ports: set[str] = set()
                candidates = list(getattr(self, "_last_scanned_devices", []) or [])
                for c in self.cache.all_devices():
                    if c.port not in {d.port for d in candidates}:
                        candidates.append(c)
                for dev in candidates:
                    if not dev.port or dev.port in seen_ports:
                        continue
                    seen_ports.add(dev.port)
                    if not dev.credential_id or dev.credential_id == "cred_esp32_unprovisioned":
                        continue
                    rec = self.keystore.get_host_key_record(dev.credential_id)
                    if not rec:
                        continue
                    try:
                        host_pub_raw = b64url_decode(rec["public_key_b64"])
                        client = ESP32Client(
                            dev.port,
                            baudrate=self.config.serial_baudrate,
                            timeout=self.config.serial_timeout,
                            transport_factory=self.transport_factory,
                            trace_callback=trace_batch.append,
                            trace_context={**trace_ctx, "credential_id": dev.credential_id},
                        )
                        client.pair_host(
                            host_key_id=str(rec["host_key_id"]),
                            host_public_key_raw=host_pub_raw,
                            idp_public_key_raw=idp_pk_raw,
                            idp_kid=idp_kid,
                        )
                        synced_ports.append({"port": dev.port, "credential_id": dev.credential_id})
                    except Exception as exc:
                        failed_ports.append(
                            {
                                "port": dev.port,
                                "credential_id": dev.credential_id,
                                "error": str(exc),
                            }
                        )

            return {
                "protocol_version": 1,
                "message_type": "SYNC_IDP_KEY_RESULT",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "request_id": request_id,
                    "status": "ok",
                    "lae_key_id": self.keystore.get_lae_key_id() or "",
                    "idp_signing_kid": idp_kid,
                    "pinned_in_la": True,
                    "synced_ports": synced_ports,
                    "failed_ports": failed_ports,
                },
            }, trace_batch
        except Exception as exc:
            logger.error("Failed syncing IDP signing key %s: %s", idp_kid, exc)
            return {
                "protocol_version": 1,
                "message_type": "SYNC_IDP_KEY_RESULT",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "request_id": request_id,
                    "status": "error",
                    "idp_signing_kid": idp_kid,
                    "pinned_in_la": False,
                    "error": str(exc),
                    "synced_ports": synced_ports,
                    "failed_ports": failed_ports,
                },
            }, trace_batch

    def _process_challenge_package_sync(self, msg: dict[str, Any]) -> dict[str, Any]:
        resp, _ = self._process_challenge_package_with_trace_sync(msg)
        return resp

    def _process_challenge_package_with_trace_sync(self, msg: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        payload = msg.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        tx_id = str(payload.get("transaction_id") or msg.get("transaction_id") or "")
        cred_id = str(payload.get("credential_id") or "")
        dsid = str(payload.get("discovery_session_id") or self.sessions.get_discovery_session() or "")
        eff_trace = dsid or tx_id
        trace_batch: list[dict[str, Any]] = []

        t_la = time.monotonic()
        try:
            if not tx_id or not cred_id:
                raise ValueError("Missing transaction_id or credential_id in AUTH_CHALLENGE_PACKAGE")
            opened = open_challenge_package(self.keystore, payload)
            chal_map, host_key_id, host_sig = verify_and_sign_challenge(
                self.keystore,
                opened.challenge_bytes,
                opened.idp_signature,
                opened.idp_signing_kid,
                expected_credential_id=cred_id,
                expected_transaction_id=tx_id,
                expected_issuer=self.config.idp_http_url,
            )
            la_dur = round((time.monotonic() - t_la) * 1000.0, 3)
            nonce_raw = bytes(chal_map["nonce"])
            trace_batch.append(
                build_trace_event(
                    stage="auth_challenge",
                    layer="crypto",
                    source_component="IDP Server",
                    target_component="Local Authenticator",
                    channel="RFC 9180 HPKE + ECDSA P-256",
                    message_type="HPKE_UNSEAL_AND_COSIGN",
                    summary=(
                        f"LA unsealed HPKE ({payload.get('lae_key_id', '')}), verified S_IDP ({opened.idp_signing_kid}), "
                        f"co-signed S_HOST ({host_key_id})"
                    ),
                    trace_id=eff_trace,
                    discovery_session_id=dsid,
                    transaction_id=tx_id,
                    credential_id=cred_id,
                    outcome="ok",
                    duration_ms=la_dur,
                    payload={
                        "lae_key_id": payload.get("lae_key_id", ""),
                        "hpke_suite": payload.get("hpke_suite", "DHKEM(X25519,HKDF-SHA256)/HKDF-SHA256/AES-128-GCM"),
                        "idp_signature_verified": True,
                        "idp_signing_kid": opened.idp_signing_kid,
                        "idp_signature_b64": b64url_encode(opened.idp_signature),
                        "host_key_id": host_key_id,
                        "host_signature_b64": b64url_encode(host_sig),
                        "challenge_sha256": hashlib.sha256(opened.challenge_bytes).hexdigest(),
                        "challenge_fields": {
                            "protocol_version": chal_map.get("protocol_version"),
                            "message_type": chal_map.get("message_type"),
                            "credential_id": chal_map.get("credential_id"),
                            "transaction_id": chal_map.get("transaction_id"),
                            "nonce_hex": nonce_raw.hex(),
                            "nonce_sha256": hashlib.sha256(nonce_raw).hexdigest(),
                            "issuer": chal_map.get("issuer"),
                            "rp_client_id": chal_map.get("rp_client_id"),
                            "issued_at": chal_map.get("issued_at"),
                            "expires_at": chal_map.get("expires_at"),
                            "host_key_id": chal_map.get("host_key_id"),
                            "idp_signing_kid": chal_map.get("idp_signing_kid"),
                        },
                    },
                )
            )
            dev = self.cache.get(cred_id)
            if not dev:
                extra_ports = self.virtual_ports_provider() if self.virtual_ports_provider else None
                devices = discover_esp32_devices(
                    self.config.explicit_serial_ports,
                    extra_ports=extra_ports,
                    baudrate=self.config.serial_baudrate,
                    timeout=self.config.serial_timeout,
                    transport_factory=self.transport_factory,
                    trace_callback=trace_batch.append,
                    trace_context={"trace_id": eff_trace, "discovery_session_id": dsid, "transaction_id": tx_id, "stage": "auth_challenge"},
                )
                self.cache.update(devices)
                dev = self.cache.get(cred_id)
            if not dev:
                raise RuntimeError(f"ESP32 credential {cred_id} not connected over USB")

            client = ESP32Client(
                dev.port,
                baudrate=self.config.serial_baudrate,
                timeout=self.config.serial_timeout,
                transport_factory=self.transport_factory,
                trace_callback=trace_batch.append,
                trace_context={
                    "trace_id": eff_trace,
                    "discovery_session_id": dsid,
                    "transaction_id": tx_id,
                    "credential_id": cred_id,
                    "stage": "auth_challenge",
                },
            )
            dev_resp = client.authenticate(
                credential_id=cred_id,
                transaction_id=tx_id,
                challenge_bytes=opened.challenge_bytes,
                idp_signature=opened.idp_signature,
                idp_signing_kid=opened.idp_signing_kid,
                host_key_id=host_key_id,
                host_signature=host_sig,
            )
            return {
                "protocol_version": 1,
                "message_type": "AUTH_RESPONSE",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "transaction_id": tx_id,
                "issued_at": int(time.time()),
                "payload": {
                    "transaction_id": tx_id,
                    "credential_id": cred_id,
                    "device_signature": b64url_encode(dev_resp["device_signature"]),
                    "monotonic_counter": dev_resp.get("monotonic_counter"),
                    "result_code": dev_resp.get("result_code", "OK"),
                },
            }, trace_batch
        except Exception as exc:
            logger.error("Challenge handling failed for tx %s: %s", tx_id, exc)
            trace_batch.append(
                build_trace_event(
                    stage="auth_challenge",
                    layer="agent",
                    source_component="Local Authenticator",
                    target_component="IDP Server",
                    channel="Local Agent Error",
                    message_type="LA_CHALLENGE_ERROR",
                    summary=f"Challenge execution failed: {type(exc).__name__}: {exc}",
                    trace_id=eff_trace,
                    discovery_session_id=dsid,
                    transaction_id=tx_id,
                    credential_id=cred_id,
                    outcome="error",
                    duration_ms=round((time.monotonic() - t_la) * 1000.0, 3),
                    payload={"error_class": type(exc).__name__, "error": str(exc)},
                )
            )
            return {
                "protocol_version": 1,
                "message_type": "AUTH_RESPONSE",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "transaction_id": tx_id,
                "issued_at": int(time.time()),
                "payload": {
                    "transaction_id": tx_id,
                    "credential_id": cred_id,
                    "device_signature": "",
                    "result_code": f"LA_ERROR:{type(exc).__name__}",
                },
            }, trace_batch

    async def _ws_session(self) -> None:
        ca_file = self.config.ca_file if self.config.use_tls else None
        conn = await connect_wss(self.config.idp_wss_url, ca_file=ca_file)
        self._conn = conn
        try:
            while not self._stop_event.is_set():
                raw = await conn.recv_text()
                if raw is None:
                    break
                try:
                    msg = json.loads(raw)
                    validate_idp_ws_message(msg)
                except Exception as exc:
                    logger.warning("Ignoring malformed IDP WebSocket message: %s", exc)
                    continue
                mtype = msg["message_type"]
                if mtype == "DISCOVERY_PROOF_CHALLENGE":
                    server_nonce = msg["payload"].get("server_nonce")
                    if not isinstance(server_nonce, str) or not server_nonce:
                        logger.warning("DISCOVERY_PROOF_CHALLENGE missing server_nonce")
                        continue
                    self._server_nonce = server_nonce
                    self._connected_event.set()
                    logger.info("Connected to IDP WSS (TLS=%s)", self.config.use_tls)
                elif mtype == "START_DISCOVERY":
                    dsid = msg["payload"].get("discovery_session_id")
                    if dsid:
                        self.sessions.set_discovery_session(dsid)
                    eff_dsid = str(dsid or self.sessions.get_discovery_session() or "")
                    trace_batch: list[dict[str, Any]] = []
                    trace_ctx = {
                        "trace_id": eff_dsid,
                        "discovery_session_id": eff_dsid,
                        "stage": "hardware_scan" if eff_dsid.startswith("probe_") else "discovery",
                    }
                    loop = asyncio.get_running_loop()
                    unresponsive: list[dict[str, Any]] = []
                    if getattr(self.config, "disable_serial_scan", False):
                        devices = []
                    else:
                        extra_ports = self.virtual_ports_provider() if self.virtual_ports_provider else None
                        devices = await loop.run_in_executor(
                            None,
                            lambda: discover_esp32_devices(
                                self.config.explicit_serial_ports,
                                extra_ports=extra_ports,
                                baudrate=self.config.serial_baudrate,
                                timeout=self.config.serial_timeout,
                                transport_factory=self.transport_factory,
                                diagnostics=unresponsive,
                                trace_callback=trace_batch.append,
                                trace_context=trace_ctx,
                            ),
                        )
                    self._last_scanned_devices = devices
                    self._last_unresponsive_ports = unresponsive
                    self.cache.update(devices)
                    await self._send_trace_events(trace_batch)
                    await self._send_discovery_proof(eff_dsid or None)
                elif mtype == "AUTH_CHALLENGE_PACKAGE":
                    loop = asyncio.get_running_loop()
                    resp_msg, trace_batch = await loop.run_in_executor(
                        None, self._process_challenge_package_with_trace_sync, msg
                    )
                    await self._send_trace_events(trace_batch)
                    await conn.send_text(json.dumps(resp_msg, separators=(",", ":")))
                elif mtype == "ENROLL_USB_DEVICE":
                    loop = asyncio.get_running_loop()
                    resp_msg, trace_batch = await loop.run_in_executor(
                        None, self._process_enroll_usb_with_trace_sync, msg
                    )
                    await self._send_trace_events(trace_batch)
                    await conn.send_text(json.dumps(resp_msg, separators=(",", ":")))
                elif mtype == "SYNC_IDP_KEY":
                    loop = asyncio.get_running_loop()
                    resp_msg, trace_batch = await loop.run_in_executor(
                        None, self._process_sync_idp_key_with_trace_sync, msg
                    )
                    await self._send_trace_events(trace_batch)
                    await conn.send_text(json.dumps(resp_msg, separators=(",", ":")))
                elif mtype == "AUTH_RESULT":
                    self._last_auth_result = msg["payload"]
                    self._auth_event.set()
        finally:
            self._connected_event.clear()
            self._conn = None
            await conn.close()

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop

        async def _supervisor():
            delay = self.config.reconnect_base_delay
            while not self._stop_event.is_set():
                try:
                    await self._ws_session()
                    delay = self.config.reconnect_base_delay
                except Exception as exc:
                    if self._stop_event.is_set():
                        break
                    logger.warning("WSS connection error (%s); retrying in %.1fs", exc, delay)
                    await asyncio.sleep(delay)
                    delay = min(delay * 2.0, self.config.reconnect_max_delay)

        try:
            loop.run_until_complete(_supervisor())
        except (asyncio.CancelledError, Exception):
            pass
        finally:
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()
