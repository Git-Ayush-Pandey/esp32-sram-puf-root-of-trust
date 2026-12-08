"""Launch the full BTP3 demonstration stack locally (IDP + Demo Website + C ESP32 Simulator + Local Authenticator)."""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (
    ROOT / "scripts",
    ROOT / "demo-website",
    ROOT / "local-authenticator",
    ROOT / "shared-protocol" / "python",
    ROOT / "idp-server",
):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(ROOT)

from app.config import IDPConfig
from app.server import IDPServerRuntime
from la_config import LAConfig
from btp3_proto.signatures import (
    b64url_decode,
    b64url_encode,
    public_key_from_pem,
    public_key_from_raw,
    public_key_to_raw,
    verify_p256_raw,
)
from btp3_proto.ws_transport import build_tls13_server_context
from crypto.key_store import KeyStore
from demo_rp import DemoWebsiteRuntime
from device_protocol.esp32_client import (
    ESP32Client,
    ESP32DeviceError,
    close_cached_serial_port,
    close_stale_serial_ports,
)
from discovery.esp32_probe import discover_esp32_devices
from flask import Flask, jsonify, render_template_string, request
from generate_certs_and_keys import generate_local_pki
from idp_client.websocket_client import LocalAuthenticatorAgent
from virtual_manager import VirtualESP32Manager
from werkzeug.serving import make_server

_STANDBY_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Portal Stopped — {{ role_name }}</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f3f6fb, #090e1a);
      --surface: light-dark(#ffffff, #111827);
      --text: light-dark(#0f172a, #f1f5f9);
      --border: light-dark(#cbd5e1, #334155);
      --ok: light-dark(#047857, #34d399);
      --err: light-dark(#b91c1c, #f87171);
      --err-bg: light-dark(#fef2f2, #321216);
      --err-border: light-dark(#fca5a5, #991b1b);
      --warn: light-dark(#92400e, #fbbf24);
      --warn-bg: light-dark(#fffbeb, #2c1e07);
      --warn-border: light-dark(#fcd34d, #92400e);
    }
    body { font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 2.5rem auto; max-width: 720px; padding: 0 1rem; color: var(--text); background: var(--bg); line-height: 1.5; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 1.65rem; box-shadow: 0 4px 16px rgb(15 23 42 / 0.08); }
    .row { display: flex; gap: 0.75rem; flex-wrap: wrap; align-items: center; margin-top: 1.1rem; }
    .btn { padding: 0.65rem 1.2rem; border-radius: 10px; border: 0; font-weight: 650; cursor: pointer; color: #fff; font-size: 0.92rem; }
    .btn-restart { background: var(--ok); }
    .btn-quit { background: #475569; }
    .btn:disabled { opacity: 0.6; cursor: wait; }
    .status { padding: 0.85rem 1rem; border-radius: 10px; margin-top: 1rem; background: var(--err-bg); border: 1.5px solid var(--err-border); color: var(--err); font-weight: 600; }
    .status-warn { background: var(--warn-bg); border-color: var(--warn-border); color: var(--warn); }
  </style>
</head>
<body>
  <main class="card">
    <h1 style="margin-top:0;">Portal Stopped ({{ role_name }})</h1>
    <p>All BTP3 backend services, Local Authenticator USB scanner, and Virtual ESP32 simulator processes have stopped cleanly and system state has been saved.</p>
    <div id="standby-status" class="status" role="status" aria-live="polite">
      Click <strong>Restart Portal</strong> to bring all services back online, or <strong>Quit Launcher</strong> to exit completely.
    </div>
    <div class="row">
      <button id="btn-restart-portal" class="btn btn-restart" type="button">Restart Portal</button>
      <button id="btn-quit-portal" class="btn btn-quit" type="button">Quit Launcher</button>
    </div>
  </main>
  <script>
    (() => {
      const restartBtn = document.getElementById("btn-restart-portal");
      const quitBtn = document.getElementById("btn-quit-portal");
      const statusEl = document.getElementById("standby-status");
      const healthPath = {{ health_path | tojson }};
      const redirectHome = window.location.pathname === "/login";

      restartBtn.addEventListener("click", async () => {
        restartBtn.disabled = true;
        quitBtn.disabled = true;
        restartBtn.textContent = "Restarting Portal…";
        statusEl.className = "status status-warn";
        statusEl.textContent = "Starting IDP, Demo Website, Local Authenticator, and scanning USB ESP32 devices…";
        try {
          const res = await fetch("/api/restart", { method: "POST", cache: "no-store" });
          if (!res.ok) throw new Error("HTTP " + res.status);
          const deadline = Date.now() + 20000;
          while (Date.now() < deadline) {
            try {
              const hr = await fetch(healthPath, { cache: "no-store" });
              if (hr.ok) {
                if (redirectHome) {
                  window.location.assign("/");
                } else {
                  window.location.reload();
                }
                return;
              }
            } catch {}
            await new Promise((r) => setTimeout(r, 250));
          }
          statusEl.textContent = "Restart triggered — refresh the page if it does not reload automatically.";
        } catch (err) {
          restartBtn.disabled = false;
          quitBtn.disabled = false;
          restartBtn.textContent = "Restart Portal";
          statusEl.className = "status";
          statusEl.textContent = "Restart failed: " + err.message;
        }
      });

      quitBtn.addEventListener("click", async () => {
        restartBtn.disabled = true;
        quitBtn.disabled = true;
        try {
          await fetch("/api/quit", { method: "POST", cache: "no-store" });
        } catch {}
        restartBtn.hidden = true;
        quitBtn.hidden = true;
        statusEl.className = "status";
        statusEl.textContent = "BTP3 launcher exited completely and released all ports. You may close these browser tabs.";
      });
    })();
  </script>
</body>
</html>
"""


class StandbyHttpRuntime:
    """Lightweight standby HTTP/HTTPS listener active only while BTP3 services are stopped."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        use_tls: bool,
        certs_dir: Path,
        cert_name: str,
        role_name: str,
        health_path: str,
        on_restart,
        on_quit,
    ):
        self.host = host
        self.port = port
        self.use_tls = use_tls
        self.certs_dir = certs_dir
        self.cert_name = cert_name
        self.role_name = role_name
        self.health_path = health_path
        self._on_restart = on_restart
        self._on_quit = on_quit
        self._server = None
        self._thread: threading.Thread | None = None

        scheme = "https" if use_tls else "http"
        self.base_url = f"{scheme}://{host}:{port}"
        self.app = Flask(f"standby_{cert_name}_{port}")
        self._register_routes()

    def _same_origin_ok(self) -> bool:
        origin = request.headers.get("Origin")
        if not origin:
            return True
        return origin.rstrip("/") in {self.base_url.rstrip("/"), request.host_url.rstrip("/")}

    def _register_routes(self) -> None:
        @self.app.get("/health")
        @self.app.get("/api/health")
        def health_stopped():
            return jsonify({"status": "stopped"}), 503

        @self.app.get("/api/lifecycle/status")
        def lifecycle_status():
            return jsonify({"status": "stopped", "restart_available": True})

        @self.app.post("/api/restart")
        def trigger_restart():
            if not self._same_origin_ok():
                return jsonify({"error": "cross_origin_forbidden"}), 403
            threading.Timer(0.05, self._on_restart).start()
            return jsonify({"status": "restarting"})

        @self.app.post("/api/quit")
        def trigger_quit():
            if not self._same_origin_ok():
                return jsonify({"error": "cross_origin_forbidden"}), 403
            threading.Timer(0.05, self._on_quit).start()
            return jsonify({"status": "quitting"})

        @self.app.route("/", defaults={"subpath": ""}, methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
        @self.app.route("/<path:subpath>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
        def stopped_fallback(subpath: str):
            if request.method != "GET" or subpath.startswith("api/"):
                return (
                    jsonify(
                        {
                            "error": "portal_stopped",
                            "restart_available": True,
                            "message": "Portal is currently stopped. Click Restart Portal to start it again.",
                        }
                    ),
                    503,
                )
            return render_template_string(
                _STANDBY_TEMPLATE,
                role_name=self.role_name,
                health_path=self.health_path,
            )

    def start(self) -> None:
        ssl_ctx = None
        if self.use_tls:
            ssl_ctx = build_tls13_server_context(
                str(self.certs_dir / f"{self.cert_name}.crt"),
                str(self.certs_dir / f"{self.cert_name}.key"),
            )
        last_exc: Exception | None = None
        for _ in range(15):
            try:
                self._server = make_server(self.host, self.port, self.app, threaded=True, ssl_context=ssl_ctx)
                self._server.block_on_close = False
                break
            except OSError as exc:
                last_exc = exc
                time.sleep(0.08)
        else:
            assert last_exc is not None
            raise last_exc
        if self.port == 0:
            self.port = self._server.server_port
            scheme = "https" if self.use_tls else "http"
            self.base_url = f"{scheme}://{self.host}:{self.port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None


def _next_hw_cred_id(taken: set[str]) -> str:
    idx = 1
    while True:
        candidate = f"cred_esp32_hw_{idx:02d}"
        if candidate not in taken:
            return candidate
        idx += 1


def _supersede_active_pairings(
    idp: IDPServerRuntime,
    credential_id: str,
    lae_key_id: str,
    *,
    keep_host_kid: str | None = None,
) -> None:
    """Revoke older duplicate active pairings for the same (credential_id, lae_key_id) when issuing a new key."""
    for p in idp.db.list_host_pairings():
        if (
            p["credential_id"] == credential_id
            and p["lae_key_id"] == lae_key_id
            and p["status"] == "active"
            and p["host_key_id"] != keep_host_kid
        ):
            idp.db.set_host_pairing_status(p["host_key_id"], "revoked")


def _setup_hardware_devices(
    *,
    idp: IDPServerRuntime,
    ks: KeyStore,
    la_cfg: LAConfig,
    lae_kid: str,
    idp_pk,
    active_kid: str,
    explicit_port: str | None,
    credential_id: str | None,
    force_enroll: bool,
) -> list[tuple[str, str, dict]]:
    """Discover, enroll (if needed), and pair ALL connected physical ESP32 devices over USB-UART."""
    ports: list[str]
    if explicit_port:
        ports = [explicit_port]
    else:
        found = discover_esp32_devices(baudrate=la_cfg.serial_baudrate, timeout=la_cfg.serial_timeout)
        ports = [d.port for d in found]

    if not ports:
        return []

    probed: list[tuple[str, ESP32Client, dict, object, dict]] = []
    for hw_port in ports:
        client = ESP32Client(hw_port, baudrate=la_cfg.serial_baudrate, timeout=la_cfg.serial_timeout)
        hw_info = client.get_info()
        disc = client.discover()
        hw_status = client.get_status()
        probed.append((hw_port, client, hw_info, disc, hw_status))

    # If multiple attached boards happen to share the same NVS credential_id, prefer keeping
    # the board whose active host_key_id already matches the local keystore.
    def _sort_key(item):
        _, _, _, disc, hw_status = item
        rec = ks.get_host_key_record(disc.credential_id) if disc.credential_id != "cred_esp32_unprovisioned" else None
        matches_host = bool(rec and hw_status.get("paired") and hw_status.get("host_key_id") == rec.get("host_key_id"))
        unprov = disc.credential_id == "cred_esp32_unprovisioned"
        return (unprov, not matches_host, item[0])

    probed.sort(key=_sort_key)

    known_cred_ids = {c["credential_id"] for c in idp.db.list_credentials()}
    assigned_this_run: set[str] = set()
    provisioned: list[tuple[str, str, dict]] = []

    for idx, (hw_port, client, hw_info, disc, hw_status) in enumerate(probed, start=1):
        if credential_id and len(probed) == 1:
            cred_id = credential_id
        elif disc.credential_id != "cred_esp32_unprovisioned" and disc.credential_id not in assigned_this_run:
            cred_id = disc.credential_id
        else:
            cred_id = _next_hw_cred_id(known_cred_ids | assigned_this_run)

        assigned_this_run.add(cred_id)
        known_cred_ids.add(cred_id)

        existing_cred = idp.db.get_credential(cred_id)
        cached_rec = idp.db.get_device_cache_by_credential(cred_id)
        chip_model = str(hw_info.get("chip_model", "ESP32"))
        fw_ver = str(hw_info.get("firmware_version", "0.1.0"))
        default_dev_num = cached_rec["device_number"] if cached_rec else f"Physical {chip_model} #{idx}"
        default_label = f"{default_dev_num} ({hw_port})" if cached_rec else f"Physical {chip_model} #{idx} ({hw_port})"

        explicit_enroll = bool(force_enroll or (credential_id and len(probed) == 1))
        need_enroll = bool(
            explicit_enroll
            and (
                force_enroll
                or disc.credential_id == "cred_esp32_unprovisioned"
                or disc.credential_id != cred_id
                or existing_cred is None
            )
        )

        if existing_cred is None and not need_enroll:
            # Leave un-enrolled or user-deleted ESP32s ready for /register rather than fabricating dummy users
            print(
                f"Physical {chip_model} on {hw_port}: unregistered ({disc.credential_id}) — ready in Registration Portal (/register)",
                flush=True,
            )
            continue

        if need_enroll:
            nonce = b64url_encode(os.urandom(24))
            already_provisioned = disc.credential_id != "cred_esp32_unprovisioned"
            enr = client.enroll_device(
                credential_id=cred_id,
                enrollment_nonce=nonce,
                force=already_provisioned,
            )
            dev_pk = public_key_from_raw(enr["device_public_key_raw"])
            pop_msg = f"BTP3-ENROLL-DEVICE-V1|{nonce}".encode("utf-8")
            if not verify_p256_raw(dev_pk, pop_msg, enr["pop_signature"]):
                raise RuntimeError(f"ESP32 enrollment proof-of-possession failed on {hw_port}")
            dev_pub_b64 = b64url_encode(enr["device_public_key_raw"])
            owner_name = cached_rec["owner_name"] if cached_rec else f"Hardware {chip_model} User #{idx}"
            if existing_cred is None:
                user = idp.db.create_user(owner_name)
                idp.db.create_credential(
                    user_id=user["user_id"],
                    device_public_key_b64=dev_pub_b64,
                    device_label=default_label,
                    firmware_version=fw_ver,
                    credential_id=cred_id,
                )
            else:
                preserved_label = str(existing_cred.get("device_label") or default_label)
                with idp.db._lock:
                    idp.db._conn.execute(
                        "UPDATE credentials SET device_public_key = ?, device_label = ?, firmware_version = ?, status = 'active', last_counter = 0 WHERE credential_id = ?",
                        (dev_pub_b64, preserved_label, fw_ver, cred_id),
                    )
            import hashlib
            puf_fp = hashlib.sha256(enr["device_public_key_raw"]).hexdigest()[:16]
            idp.db.upsert_device_cache(
                owner_name=owner_name,
                device_number=default_dev_num,
                credential_id=cred_id,
                puf_fingerprint=puf_fp,
                transport="usb",
                chip_model=chip_model,
                port=hw_port,
                usb_serial=str(getattr(disc, "usb_serial", "") or ""),
                status="active",
            )
            print(
                f"Enrolled physical {chip_model} on {hw_port}: cred_id={cred_id} "
                f"(SRAM PUF ones={enr['sram_ones_pct']}%, PoP verified)",
                flush=True,
            )
        elif existing_cred:
            # Preserve user's registered owner name and designated device label across restarts
            if existing_cred.get("firmware_version") != fw_ver:
                with idp.db._lock:
                    idp.db._conn.execute(
                        "UPDATE credentials SET firmware_version = ? WHERE credential_id = ?",
                        (fw_ver, cred_id),
                    )
            if not cached_rec:
                import hashlib
                u_row = idp.db.get_user(existing_cred["user_id"])
                lbl = str(existing_cred.get("device_label") or cred_id)
                dev_num = lbl.split(" (", 1)[0] if " (" in lbl else lbl
                try:
                    puf_fp = hashlib.sha256(b64url_decode(existing_cred["device_public_key"])).hexdigest()[:16]
                except Exception:
                    puf_fp = ""
                idp.db.upsert_device_cache(
                    owner_name=str(u_row["display_name"] if u_row else f"Hardware {chip_model} User #{idx}"),
                    device_number=dev_num,
                    credential_id=cred_id,
                    puf_fingerprint=puf_fp,
                    transport="usb",
                    chip_model=chip_model,
                    port=hw_port,
                    usb_serial=str(getattr(disc, "usb_serial", "") or ""),
                    status=str(existing_cred.get("status") or "active"),
                )

        host_rec = ks.get_host_key_record(cred_id)
        stale_hw_host = hw_status.get("host_key_id") if hw_status.get("paired") else None
        created_new_host_key = force_enroll or host_rec is None
        if created_new_host_key:
            if stale_hw_host:
                try:
                    client.revoke_pairing(str(stale_hw_host))
                except ESP32DeviceError:
                    pass
            host_kid, host_pub = ks.create_host_key_for_credential(cred_id)
        else:
            host_kid = str(host_rec["host_key_id"])
            host_pub = b64url_decode(host_rec["public_key_b64"])
            if stale_hw_host and str(stale_hw_host) != host_kid:
                try:
                    client.revoke_pairing(str(stale_hw_host))
                except ESP32DeviceError:
                    pass

        _supersede_active_pairings(idp, cred_id, lae_kid, keep_host_kid=host_kid)

        existing_pairing = idp.db.get_host_pairing(host_kid)
        if not existing_pairing:
            idp.db.create_host_pairing(
                credential_id=cred_id,
                lae_key_id=lae_kid,
                host_public_key_b64=b64url_encode(host_pub),
                host_key_id=host_kid,
            )
        elif force_enroll and existing_pairing["status"] != "active":
            idp.db.set_host_pairing_status(host_kid, "active")

        latest_cred = idp.db.get_credential(cred_id)
        latest_pairing = idp.db.get_host_pairing(host_kid)
        if latest_cred and latest_cred["status"] != "active":
            print(
                f"WARNING: Physical ESP32 on {hw_port} ({cred_id}) is '{latest_cred['status']}' in IDP registry "
                "(use Admin Console Reactivate or --force-enroll to re-enable).",
                flush=True,
            )
        if latest_pairing and latest_pairing["status"] != "active":
            print(
                f"WARNING: Host pairing {host_kid} for {hw_port} ({cred_id}) is '{latest_pairing['status']}' in IDP registry "
                "(use Admin Console Reactivate or --force-enroll to re-enable).",
                flush=True,
            )

        client.pair_host(
            host_key_id=host_kid,
            host_public_key_raw=host_pub,
            idp_public_key_raw=public_key_to_raw(idp_pk),
            idp_kid=active_kid,
        )
        provisioned.append((hw_port, cred_id, hw_info))
    return provisioned


def _wait_ports_ready(host: str, ports: list[int], timeout_s: float = 5.0) -> None:
    """Block briefly until all local HTTP server ports accept TCP connections."""
    deadline = time.monotonic() + timeout_s
    remaining = set(ports)
    while remaining and time.monotonic() < deadline:
        for port in list(remaining):
            try:
                with socket.create_connection((host, port), timeout=0.25):
                    remaining.discard(port)
            except OSError:
                pass
        if remaining:
            time.sleep(0.05)


def _open_portal_windows(urls: list[str]) -> None:
    """Open all portal URLs simultaneously in the user's default browser."""
    if not urls:
        return
    if sys.platform == "darwin" and os.path.exists("/usr/bin/open"):
        try:
            subprocess.Popen(
                ["/usr/bin/open", *urls],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except Exception:
            pass

    def _open_one(u: str) -> None:
        try:
            webbrowser.open_new_tab(u)
        except Exception:
            pass

    threads = [threading.Thread(target=_open_one, args=(u,), daemon=True) for u in urls]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=1.5)


def _start_runtime_with_retry(start_fn, *, allow_retry: bool) -> None:
    attempts = 15 if allow_retry else 1
    last_exc: Exception | None = None
    for idx in range(attempts):
        try:
            start_fn()
            return
        except OSError as exc:
            last_exc = exc
            if idx + 1 < attempts:
                time.sleep(0.08)
    assert last_exc is not None
    raise last_exc


def _run_portal_cycle(
    args: argparse.Namespace,
    *,
    data_dir: Path,
    certs: dict[str, Path],
    browser_tls: bool,
    open_browser: bool,
    restart_enabled: bool,
    idp_http_port: int = 8443,
    idp_wss_port: int = 8444,
    demo_port: int = 8445,
    retry_bind: bool = False,
) -> tuple[str, tuple[int, int, int]]:
    """Start IDP, Local Authenticator, USB/Virtual ESP32s, and Demo RP; block until stop/quit."""
    demo_scheme = "https" if browser_tls else "http"
    action_lock = threading.Lock()
    pending_action = {"mode": None}
    wake_event = threading.Event()

    def _signal(mode: str) -> None:
        with action_lock:
            if pending_action["mode"] is None or mode == "quit":
                pending_action["mode"] = mode
                wake_event.set()

    idp_cfg = IDPConfig(
        http_port=idp_http_port,
        wss_port=idp_wss_port,
        use_tls=True,
        http_use_tls=browser_tls,
        db_path=str(data_dir / "idp.sqlite3"),
        keys_dir=str(data_dir / "keys"),
        certs_dir=str(data_dir / "certs"),
        enable_demo_agent_discovery=True,
        device_mode="hardware" if args.hardware else "unified",
        demo_url=f"{demo_scheme}://127.0.0.1:{demo_port}" if demo_port else "",
    )
    idp = IDPServerRuntime(
        idp_cfg,
        shutdown_callback=lambda: _signal("stop"),
        quit_callback=lambda: _signal("quit"),
        restart_enabled=restart_enabled,
    )
    idp.set_ready(False)
    try:
        _start_runtime_with_retry(idp.start, allow_retry=retry_bind)
    except OSError as exc:
        print(
            f"ERROR: Could not bind IDP port {idp_cfg.http_port}/{idp_cfg.wss_port} ({exc}). "
            "Stop any already-running BTP3 instance first.",
            file=sys.stderr,
        )
        idp.db.close()
        return "error", (idp_http_port, idp_wss_port, demo_port)

    la_cfg = LAConfig(
        idp_wss_url=idp_cfg.wss_url,
        idp_http_url=idp_cfg.issuer,
        ca_file=str(certs["ca_cert"]),
        use_tls=True,
        keystore_path=str(data_dir / "la_keystore.json"),
    )
    ks = KeyStore(la_cfg.keystore_path)
    lae_kid, lae_pub = ks.ensure_lae_keypair()
    if not idp.db.get_authenticator_instance(lae_kid):
        idp.db.register_authenticator_instance(
            lae_public_key_b64=b64url_encode(lae_pub),
            label="Dev Laptop Local Authenticator",
            lae_key_id=lae_kid,
        )

    chal_keys = idp.keys.get_challenge_public_keys()
    active_kid = idp.keys.active_challenge_kid
    idp_pk = public_key_from_pem(chal_keys[active_kid]["public_key_pem"].encode("ascii"))
    ks.pin_idp_public_key(active_kid, idp_pk)

    for cred in idp.db.list_credentials():
        hk_rec = ks.get_host_key_record(cred["credential_id"])
        if hk_rec and hk_rec.get("host_key_id"):
            _supersede_active_pairings(
                idp,
                cred["credential_id"],
                lae_kid,
                keep_host_kid=str(hk_rec["host_key_id"]),
            )

    vm: VirtualESP32Manager | None = None
    hw_devices: list[tuple[str, str, dict]] = []
    try:
        hw_devices = _setup_hardware_devices(
            idp=idp,
            ks=ks,
            la_cfg=la_cfg,
            lae_kid=lae_kid,
            idp_pk=idp_pk,
            active_kid=active_kid,
            explicit_port=args.port,
            credential_id=args.credential_id,
            force_enroll=args.force_enroll,
        )
        la_cfg.explicit_serial_ports = [args.port] if args.port else []

        vm = VirtualESP32Manager(
            root_dir=ROOT,
            data_dir=data_dir,
            idp=idp,
            ks=ks,
            lae_kid=lae_kid,
        )
        idp.set_virtual_manager(vm)
        if vm.has_saved_state():
            vm.restore_saved_slots()
        elif not args.hardware:
            for _ in range(max(0, args.sim_count)):
                vm.spawn_demo()
            for _ in range(max(0, args.sim_unprovisioned)):
                vm.spawn_blank()
            vm._sync_state_locked()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        for hw_port, _, _ in hw_devices:
            close_cached_serial_port(hw_port)
        if vm is not None:
            vm.clear_all(preserve_state=True)
        idp.stop()
        return "error", (idp_cfg.http_port, idp_cfg.wss_port, demo_port)

    agent = LocalAuthenticatorAgent(
        la_cfg,
        ks,
        virtual_ports_provider=vm.list_ports if vm is not None else None,
    )
    agent.start_background()
    agent.wait_connected(timeout=5.0)

    demo = DemoWebsiteRuntime(
        port=demo_port,
        use_tls=browser_tls,
        idp_issuer=idp_cfg.issuer,
        client_id="demo-portal-client",
        ca_file=str(certs["ca_cert"]) if browser_tls else None,
        certs_dir=str(data_dir / "certs") if browser_tls else None,
        shutdown_callback=lambda: _signal("stop"),
        quit_callback=lambda: _signal("quit"),
        restart_enabled=restart_enabled,
    )
    try:
        _start_runtime_with_retry(demo.start, allow_retry=retry_bind)
    except OSError as exc:
        print(f"ERROR: Could not bind demo website port {demo_port} ({exc}). Stop any existing instance first.", file=sys.stderr)
        agent.stop()
        for hw_port, _, _ in hw_devices:
            close_cached_serial_port(hw_port)
        if vm is not None:
            vm.clear_all(preserve_state=True)
        idp.stop()
        return "error", (idp_cfg.http_port, idp_cfg.wss_port, demo_port)

    idp_cfg.demo_url = demo.base_url
    idp.db.upsert_oidc_client(
        client_id="demo-portal-client",
        client_name="Acme Research Portal",
        redirect_uris=[demo.redirect_uri],
    )

    print("=== BTP3 Portal Running ===", flush=True)
    print(f"Mode:                         {'Physical USB Hardware (--hardware)' if args.hardware else 'Full Control Panel (Physical USB + Virtual Lab)'}", flush=True)
    print(f"Full Control Panel:           {idp_cfg.issuer}", flush=True)
    print(f"Registrations Portal:         {idp_cfg.issuer}/registrations", flush=True)
    print(f"Register ESP32:               {idp_cfg.issuer}/register", flush=True)
    print(f"System Logs Architecture:     {idp_cfg.issuer}/logs", flush=True)
    print(f"Demo Sign-in Portal:          {demo.base_url}", flush=True)
    print(f"IDP WSS Agent Gateway:        {idp_cfg.wss_url}", flush=True)
    if not hw_devices:
        print("Physical USB ESP32s:          0 connected (auto-detected when plugged in)", flush=True)
    else:
        for hw_port, cred_id, hw_info in hw_devices:
            chip = hw_info.get("chip_model", "ESP32")
            fw = hw_info.get("firmware_version", "0.1.0")
            print(f"Physical {chip}:             {hw_port} (cred_id={cred_id}, fw={fw})", flush=True)
    if vm is not None:
        vdevs = vm.list_devices()
        if not vdevs:
            print("Virtual ESP32 Simulators:     0 running (create virtual ESP32s in Full Control Panel)", flush=True)
        else:
            for vd in vdevs:
                print(f"Virtual ESP32 ({vd['kind']}):        {vd['port']} (cred_id={vd['initial_credential_id']})", flush=True)

    _wait_ports_ready("127.0.0.1", [idp_cfg.http_port, demo.port], timeout_s=5.0)
    idp.set_ready(True)
    portal_urls = [
        idp_cfg.issuer,
        f"{idp_cfg.issuer}/registrations",
        f"{idp_cfg.issuer}/register",
        f"{idp_cfg.issuer}/logs",
        demo.base_url,
    ]
    if open_browser:
        print("Opening all portal windows simultaneously in your browser...", flush=True)
        _open_portal_windows(portal_urls)

    try:
        while not wake_event.is_set():
            wake_event.wait(timeout=0.5)
    except KeyboardInterrupt:
        with action_lock:
            pending_action["mode"] = "quit"
    finally:
        print("Stopping all BTP3 processes (Demo Website, Local Authenticator, Virtual ESP32s, IDP)...", flush=True)
        try:
            idp.db.write_state_snapshot({"stopped_at": int(time.time())})
        except Exception:
            pass
        demo.stop()
        agent.stop()
        for hw_port, _, _ in hw_devices:
            close_cached_serial_port(hw_port)
        close_stale_serial_ports(set())
        if vm is not None:
            vm.clear_all(preserve_state=True)
        idp.stop()
        print("All BTP3 processes stopped (cache & system state saved).", flush=True)

    bound = (idp_cfg.http_port, idp_cfg.wss_port, demo.port)
    return pending_action["mode"] or "quit", bound


def _run_standby_wait(*, idp_port: int, demo_port: int, browser_tls: bool, certs_dir: Path) -> str:
    """Wait in lightweight standby on IDP and Demo ports until browser Restart or Quit."""
    action_lock = threading.Lock()
    standby_action = {"mode": None}
    standby_event = threading.Event()

    def _signal(mode: str) -> None:
        with action_lock:
            if standby_action["mode"] is None or mode == "quit":
                standby_action["mode"] = mode
                standby_event.set()

    idp_standby = StandbyHttpRuntime(
        host="127.0.0.1",
        port=idp_port,
        use_tls=browser_tls,
        certs_dir=certs_dir,
        cert_name="idp",
        role_name="IDP Portal",
        health_path="/health",
        on_restart=lambda: _signal("restart"),
        on_quit=lambda: _signal("quit"),
    )
    demo_standby = StandbyHttpRuntime(
        host="127.0.0.1",
        port=demo_port,
        use_tls=browser_tls,
        certs_dir=certs_dir,
        cert_name="demo",
        role_name="Acme Research Portal",
        health_path="/api/health",
        on_restart=lambda: _signal("restart"),
        on_quit=lambda: _signal("quit"),
    )
    idp_standby.start()
    try:
        demo_standby.start()
    except Exception:
        idp_standby.stop()
        raise

    print(
        f"Standby active on {idp_standby.base_url} and {demo_standby.base_url}. "
        "Click Restart Portal in your browser to start again, or Ctrl+C to quit.",
        flush=True,
    )
    try:
        while not standby_event.is_set():
            standby_event.wait(timeout=0.5)
    except KeyboardInterrupt:
        with action_lock:
            standby_action["mode"] = "quit"
    finally:
        demo_standby.stop()
        idp_standby.stop()

    return standby_action["mode"] or "quit"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local BTP3 demonstration stack")
    parser.add_argument(
        "--browser-http",
        action="store_true",
        help="Serve local loopback browser endpoints over HTTP (now the default for zero-warning auto-open)",
    )
    parser.add_argument(
        "--browser-https",
        action="store_true",
        help="Serve local loopback browser endpoints over HTTPS (self-signed dev CA) while keeping WSS on TLS 1.3",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open portal browser windows on startup",
    )
    parser.add_argument(
        "--hardware",
        action="store_true",
        help="Disable the Portal's Virtual Simulator Lab (physical USB ESP32 scanning only)",
    )
    parser.add_argument(
        "--sim-count",
        type=int,
        default=1,
        help="Initial number of demo virtual C ESP32 simulators booted inside the Portal (default: 1)",
    )
    parser.add_argument(
        "--sim-unprovisioned",
        type=int,
        default=0,
        help="Initial number of blank unprovisioned virtual C ESP32 simulators booted inside the Portal (default: 0)",
    )
    parser.add_argument(
        "--port",
        default=None,
        help="Optional explicit ESP32 serial port (e.g. /dev/cu.usbserial-0001) when using --hardware; omit to auto-scan all USB ESP32s",
    )
    parser.add_argument(
        "--credential-id",
        default=None,
        help="Credential ID to use or enroll when a single physical ESP32 is connected in --hardware mode",
    )
    parser.add_argument(
        "--force-enroll",
        action="store_true",
        help="Force fresh SRAM-PUF re-enrollment and re-activation on connected physical ESP32(s) in --hardware mode",
    )
    parser.add_argument(
        "--exit-on-stop",
        action="store_true",
        help="Exit the launcher process immediately on Stop instead of waiting in browser standby for Restart",
    )
    args = parser.parse_args(argv)
    browser_tls = bool(args.browser_https and not args.browser_http)
    open_browser = not args.no_browser and os.environ.get("BTP3_NO_BROWSER", "0") != "1"
    restart_enabled = not args.exit_on_stop

    data_dir = ROOT / "data"
    certs = generate_local_pki(data_dir / "certs")
    certs_dir = data_dir / "certs"

    cycle = 0
    while True:
        action, (bound_idp, _bound_wss, bound_demo) = _run_portal_cycle(
            args,
            data_dir=data_dir,
            certs=certs,
            browser_tls=browser_tls,
            open_browser=open_browser and (cycle == 0),
            restart_enabled=restart_enabled,
            retry_bind=(cycle > 0),
        )
        if action == "error":
            return 1
        if action == "quit" or not restart_enabled:
            return 0
        next_action = _run_standby_wait(
            idp_port=bound_idp,
            demo_port=bound_demo,
            browser_tls=browser_tls,
            certs_dir=certs_dir,
        )
        if next_action != "restart":
            return 0
        print("Restarting BTP3 Unified Portal...", flush=True)
        cycle += 1


if __name__ == "__main__":
    raise SystemExit(main())
