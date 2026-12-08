"""IDP Server assembly: Flask HTTPS/HTTP app + asyncio TLS 1.3 WebSocket Agent Gateway."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

# Ensure shared-protocol and idp-server roots are importable; auto-switch to .venv if run with system python3
IDP_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = IDP_ROOT.parent
SHARED_PY = PROJECT_ROOT / "shared-protocol" / "python"
for _p in (str(SHARED_PY), str(IDP_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(PROJECT_ROOT)

from flask import Flask
from werkzeug.serving import make_server

from app.config import IDPConfig
from app.key_manager import IDPKeyManager
from btp3_proto.ws_transport import WebSocketConn, build_tls13_server_context, start_wss_server
from challenge_service.service import ChallengeService
from credentials.routes import create_admin_blueprint
from database.db import IDPDatabase
from discovery.service import AgentHub
from oidc.routes import create_oidc_blueprint
from verification.service import VerificationService


class IDPServerRuntime:
    """Runs the IDP Flask app and WSS Agent Gateway together cleanly in-process or standalone."""

    def __init__(
        self,
        config: IDPConfig | None = None,
        *,
        virtual_manager: Any = None,
        shutdown_callback: Any = None,
        quit_callback: Any = None,
        restart_enabled: bool = False,
    ):
        self.config = config or IDPConfig()
        self.db = IDPDatabase(self.config.db_path)
        self.db.backfill_device_cache_if_needed()
        self.keys = IDPKeyManager(self.config.keys_dir, self.db)
        self.hub = AgentHub(self.db)
        self.keys.set_auto_rotate_callback(
            lambda kid, pub_b64, sync_devices: self.hub.sync_idp_key_to_agents(
                idp_signing_kid=kid,
                idp_public_key_raw_b64=pub_b64,
                sync_devices=sync_devices,
            )
        )
        self.virtual_manager = virtual_manager
        self._shutdown_callback = shutdown_callback
        self._quit_callback = quit_callback
        self._restart_enabled = bool(restart_enabled)
        self._ready = True
        self.challenges = ChallengeService(self.config, self.db, self.keys, self.hub)
        self.verifier = VerificationService(self.db)

        template_dir = str(IDP_ROOT.parent / "idp-web" / "templates")
        static_dir = str(IDP_ROOT.parent / "idp-web" / "static")
        self.flask_app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
        self.flask_app.register_blueprint(
            create_oidc_blueprint(
                self.config,
                self.db,
                self.keys,
                self.hub,
                self.challenges,
                get_shutdown_callback=lambda: self._shutdown_callback,
                get_quit_callback=lambda: self._quit_callback,
                get_restart_enabled=lambda: self._restart_enabled,
            )
        )
        self.flask_app.register_blueprint(
            create_admin_blueprint(
                self.config,
                self.db,
                self.keys,
                hub=self.hub,
                get_virtual_manager=lambda: self.virtual_manager,
                get_shutdown_callback=lambda: self._shutdown_callback,
                get_quit_callback=lambda: self._quit_callback,
                get_restart_enabled=lambda: self._restart_enabled,
                get_ready=lambda: self._ready,
            )
        )

        self._ws_loop: asyncio.AbstractEventLoop | None = None
        self._ws_server: asyncio.AbstractServer | None = None
        self._ws_stop_event: asyncio.Event | None = None
        self._ws_thread: threading.Thread | None = None
        self._http_server = None
        self._http_thread: threading.Thread | None = None
        self._ws_ready = threading.Event()
        self._ws_error: Exception | None = None

    def set_virtual_manager(self, virtual_manager: Any) -> None:
        self.virtual_manager = virtual_manager

    def set_shutdown_callback(self, shutdown_callback: Any) -> None:
        self._shutdown_callback = shutdown_callback

    def set_quit_callback(self, quit_callback: Any) -> None:
        self._quit_callback = quit_callback

    def set_restart_enabled(self, enabled: bool) -> None:
        self._restart_enabled = bool(enabled)

    def set_ready(self, ready: bool) -> None:
        self._ready = bool(ready)

    async def _handle_agent_ws(self, conn: WebSocketConn) -> None:
        assert self._ws_loop is not None
        sess = self.hub.register_connection(conn, self._ws_loop)
        try:
            # Step 1: Send DISCOVERY_PROOF_CHALLENGE with fresh server nonce (Sec 7.2)
            challenge_msg = {
                "protocol_version": 1,
                "message_type": "DISCOVERY_PROOF_CHALLENGE",
                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                "issued_at": int(time.time()),
                "payload": {
                    "agent_session_id": sess.agent_session_id,
                    "server_nonce": sess.server_nonce,
                },
            }
            await conn.send_text(json.dumps(challenge_msg, separators=(",", ":")))

            while True:
                raw = await conn.recv_text()
                if raw is None:
                    break
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    await conn.send_text(
                        json.dumps(
                            {
                                "protocol_version": 1,
                                "message_type": "ERROR",
                                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                                "payload": {"error": "invalid_json"},
                            }
                        )
                    )
                    continue

                if not isinstance(msg, dict) or msg.get("protocol_version") != 1:
                    await conn.send_text(
                        json.dumps(
                            {
                                "protocol_version": 1,
                                "message_type": "ERROR",
                                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                                "payload": {"error": "invalid_message_envelope"},
                            }
                        )
                    )
                    continue

                mtype = msg.get("message_type")
                if mtype == "AGENT_CONNECT":
                    await conn.send_text(
                        json.dumps(
                            {
                                "protocol_version": 1,
                                "message_type": "AGENT_STATUS",
                                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                                "payload": {
                                    "agent_session_id": sess.agent_session_id,
                                    "server_nonce": sess.server_nonce,
                                },
                            }
                        )
                    )
                elif mtype == "DISCOVERY_PROOF":
                    res = self.hub.process_discovery_report(sess, msg)
                    await conn.send_text(
                        json.dumps(
                            {
                                "protocol_version": 1,
                                "message_type": "DISCOVERY_REPORT",
                                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                                "payload": res,
                            }
                        )
                    )
                elif mtype == "AUTH_RESPONSE":
                    res = self.verifier.verify_auth_response(msg)
                    await conn.send_text(
                        json.dumps(
                            {
                                "protocol_version": 1,
                                "message_type": "AUTH_RESULT",
                                "message_id": f"msg_{uuid.uuid4().hex[:16]}",
                                "transaction_id": res.get("transaction_id"),
                                "payload": {"status": res["status"], "reason": res.get("reason")},
                            }
                        )
                    )
                elif mtype == "ENROLL_USB_RESULT":
                    self.hub.process_enroll_result(sess, msg)
                elif mtype == "SYNC_IDP_KEY_RESULT":
                    self.hub.process_sync_idp_key_result(sess, msg)
                elif mtype == "TRACE_EVENTS":
                    self.hub.process_trace_events(sess, msg)
                elif mtype == "AGENT_DISCONNECT":
                    break
        finally:
            self.hub.unregister_connection(sess.agent_session_id)

    def _run_ws_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._ws_loop = loop
        ssl_ctx = None
        if self.config.use_tls:
            certs = Path(self.config.certs_dir)
            ssl_ctx = build_tls13_server_context(str(certs / "idp.crt"), str(certs / "idp.key"))

        async def _boot():
            server = await start_wss_server(
                self.config.host,
                self.config.wss_port,
                "/agent/v1",
                self._handle_agent_ws,
                ssl_context=ssl_ctx,
            )
            self._ws_server = server
            self._ws_stop_event = asyncio.Event()
            # Update port if port 0 was passed
            if self.config.wss_port == 0:
                sock_port = server.sockets[0].getsockname()[1]
                self.config.wss_port = sock_port
                ws_scheme = "wss" if self.config.use_tls else "ws"
                self.config.wss_url = f"{ws_scheme}://{self.host_display()}:{sock_port}/agent/v1"
            self._ws_ready.set()
            async with server:
                await self._ws_stop_event.wait()

        try:
            loop.run_until_complete(_boot())
        except Exception as exc:
            self._ws_error = exc
            self._ws_ready.set()
        finally:
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()

    def host_display(self) -> str:
        return self.config.host

    def start(self) -> None:
        self._ws_error = None
        self._ws_ready.clear()
        self._ws_thread = threading.Thread(target=self._run_ws_loop, daemon=True)
        self._ws_thread.start()
        self._ws_ready.wait(timeout=5.0)
        if self._ws_error is not None:
            raise self._ws_error

        ssl_ctx = None
        effective_http_tls = self.config.use_tls if self.config.http_use_tls is None else self.config.http_use_tls
        if effective_http_tls:
            certs = Path(self.config.certs_dir)
            ssl_ctx = build_tls13_server_context(str(certs / "idp.crt"), str(certs / "idp.key"))

        self._http_server = make_server(
            self.config.host,
            self.config.http_port,
            self.flask_app,
            threaded=True,
            ssl_context=ssl_ctx,
        )
        self._http_server.block_on_close = False
        if self.config.http_port == 0:
            self.config.http_port = self._http_server.server_port
            scheme = "https" if effective_http_tls else "http"
            self.config.issuer = f"{scheme}://{self.config.host}:{self.config.http_port}"

        self._http_thread = threading.Thread(target=self._http_server.serve_forever, daemon=True)
        self._http_thread.start()

    def stop(self) -> None:
        self.keys.stop_scheduler()
        if self._http_server:
            self._http_server.shutdown()
            self._http_server.server_close()
        if self._ws_loop and self._ws_loop.is_running() and self._ws_stop_event:
            self._ws_loop.call_soon_threadsafe(self._ws_stop_event.set)
        if self._ws_thread and self._ws_thread.is_alive():
            self._ws_thread.join(timeout=2.0)
        self.db.close()


if __name__ == "__main__":
    cfg = IDPConfig()
    effective_http_tls = cfg.use_tls if cfg.http_use_tls is None else cfg.http_use_tls
    if cfg.use_tls or effective_http_tls:
        certs_dir = Path(cfg.certs_dir)
        if not (certs_dir / "idp.crt").exists():
            scripts_dir = str(PROJECT_ROOT / "scripts")
            if scripts_dir not in sys.path:
                sys.path.insert(0, scripts_dir)
            from generate_certs_and_keys import generate_local_pki

            generate_local_pki(certs_dir)
    runtime = IDPServerRuntime(cfg)
    runtime.start()
    print(f"PUF IDP listening on {runtime.config.issuer} (WSS agent gateway: {runtime.config.wss_url})", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        runtime.stop()
