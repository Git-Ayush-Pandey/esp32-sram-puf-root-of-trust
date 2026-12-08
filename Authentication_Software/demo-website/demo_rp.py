"""Demo Participating Website (OIDC Relying Party + PKCE) — 'Acme Research Portal'."""

from __future__ import annotations

import hashlib
import os
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_SHARED_PY = _PROJECT_ROOT / "shared-protocol" / "python"
if str(_SHARED_PY) not in sys.path:
    sys.path.insert(0, str(_SHARED_PY))

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(_PROJECT_ROOT)

import requests
from flask import Flask, jsonify, redirect, render_template_string, request, session
from werkzeug.serving import make_server

from btp3_proto.signatures import SignatureError, b64url_encode, verify_jwt_es256
from btp3_proto.ws_transport import build_tls13_server_context

RP_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
  try {
    var savedScheme = localStorage.getItem("color-scheme");
    if (savedScheme === "light" || savedScheme === "dark") {
      document.querySelector('meta[name="color-scheme"]').setAttribute("content", savedScheme);
    }
  } catch (e) {}
  </script>
  <title>Demo Sign-in Portal — BTP3</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f3f6fb, #090e1a);
      --surface: light-dark(#ffffff, #111827);
      --surface-alt: light-dark(#f8fafd, #172135);
      --text: light-dark(#0f172a, #f1f5f9);
      --muted: light-dark(#475569, #94a3b8);
      --border: light-dark(#cbd5e1, #334155);
      --accent: light-dark(#1d4ed8, #60a5fa);
      --accent-ink: light-dark(#ffffff, #071327);
      --accent-soft: light-dark(#dbeafe, #172a4f);
      --ok: light-dark(#047857, #34d399);
      --ok-bg: light-dark(#ecfdf5, #0a2a21);
      --ok-border: light-dark(#6ee7b7, #065f46);
      --err: light-dark(#b91c1c, #f87171);
      --err-bg: light-dark(#fef2f2, #321216);
      --err-border: light-dark(#fca5a5, #991b1b);
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }
    *, *::before, *::after { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      min-block-size: 100dvb;
    }
    :focus-visible { outline: 2.5px solid var(--accent); outline-offset: 2px; }
    header.site-bar {
      background: var(--surface);
      border-block-end: 1px solid var(--border);
      padding: 0.75rem clamp(1rem, 3vw, 1.75rem);
    }
    .bar-inner {
      max-inline-size: 980px;
      margin-inline: auto;
      display: flex;
      flex-wrap: wrap;
      align-items: safe center;
      justify-content: space-between;
      gap: 0.75rem;
    }
    .nav-links { display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }
    .nav-links a {
      text-decoration: none;
      color: var(--text);
      font-weight: 600;
      font-size: 0.9rem;
      padding: 0.42rem 0.75rem;
      border-radius: 8px;
    }
    .nav-links a:hover { background: var(--surface-alt); }
    .nav-links a[aria-current="page"] { background: var(--accent-soft); color: var(--accent); }
    main { max-inline-size: 860px; margin-inline: auto; padding: 1.75rem clamp(1rem, 3vw, 1.5rem); }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: clamp(1.25rem, 3vw, 1.85rem);
      box-shadow: 0 2px 12px rgb(15 23 42 / 0.06);
    }
    .row { display: flex; gap: 0.65rem; flex-wrap: wrap; align-items: safe center; }
    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem;
      padding: 0.62rem 1.15rem; border-radius: 10px;
      background: var(--accent); color: var(--accent-ink);
      text-decoration: none; font-weight: 650; border: 1.5px solid transparent; cursor: pointer; font-size: 0.92rem;
    }
    .btn-secondary { background: var(--surface-alt); color: var(--text); border-color: var(--border); }
    .btn-ok { background: var(--ok); color: #fff; }
    .btn-out { background: var(--err); color: #fff; }
    .btn:disabled { opacity: 0.55; cursor: wait; }
    .status-box { padding: 0.85rem 1rem; border-radius: 10px; border: 1.5px solid var(--border); margin-block: 0.85rem; font-weight: 600; }
    .status-ok { background: var(--ok-bg); border-color: var(--ok-border); color: var(--ok); }
    .status-err { background: var(--err-bg); border-color: var(--err-border); color: var(--err); }
    .badge { display: inline-block; padding: 0.2rem 0.6rem; border-radius: 999px; font-size: 0.78rem; font-weight: 700; border: 1px solid var(--ok-border); background: var(--ok-bg); color: var(--ok); }
    pre { overflow-x: auto; padding: 0.85rem; border-radius: 10px; background: var(--surface-alt); border: 1px solid var(--border); font-size: 0.85rem; }
  </style>
</head>
<body>
  <header class="site-bar">
    <div class="bar-inner">
      <strong>Demo Sign-in Portal</strong>
      <nav class="nav-links" aria-label="Portal navigation">
        <a href="{{ idp_issuer }}/">Full Control Panel</a>
        <a href="{{ idp_issuer }}/registrations">Registrations</a>
        <a href="{{ idp_issuer }}/register">Register ESP32</a>
        <a href="{{ idp_issuer }}/logs">System Logs</a>
        <a href="/" aria-current="page">Demo Sign-in Portal</a>
      </nav>
    </div>
  </header>
  <main>
    <section class="card">
      <h1 style="margin:0 0 0.35rem;">Demo Sign-in Portal</h1>
      <p style="margin:0 0 1.2rem;color:var(--muted);">OpenID Connect Relying Party protected by physical &amp; virtual ESP32 PUF hardware authentication.</p>
      {% if error %}
        <div class="status-box status-err" role="alert"><strong>Login Error:</strong> {{ error }}</div>
      {% endif %}
      {% if user %}
        <div class="status-box status-ok">
          Authenticated as <strong>{{ user.name }}</strong> · <span class="badge">PUF Verified</span>
        </div>
        <p>Subject: <code>{{ user.sub }}</code> · Methods (<code>amr</code>): <code>{{ user.amr }}</code></p>
        <details style="margin-block-end:1.1rem;">
          <summary style="cursor:pointer;font-weight:700;">View Verified ID Token Claims</summary>
          <pre>{{ claims_json }}</pre>
        </details>
        <form method="post" action="/logout" class="row">
          <button class="btn btn-secondary" type="submit">Sign out</button>
          {% if shutdown_enabled %}
          <button id="btn-demo-exit" class="btn btn-out" type="button" data-restart="{{ '1' if restart_enabled else '0' }}">Exit Portal</button>
          {% if restart_enabled %}
          <button id="btn-demo-restart" class="btn btn-ok" type="button" hidden>Restart Portal</button>
          <button id="btn-demo-quit" class="btn btn-secondary" type="button" hidden>Quit Launcher</button>
          {% endif %}
          {% endif %}
        </form>
      {% else %}
        <div class="row">
          <a class="btn" href="/login">Sign in with ESP32</a>
          <a class="btn btn-secondary" href="{{ idp_issuer }}/">Full Control Panel</a>
          <a class="btn btn-secondary" href="{{ idp_issuer }}/registrations">Registrations</a>
          {% if shutdown_enabled %}
          <button id="btn-demo-exit" class="btn btn-out" type="button" data-restart="{{ '1' if restart_enabled else '0' }}">Exit Portal</button>
          {% if restart_enabled %}
          <button id="btn-demo-restart" class="btn btn-ok" type="button" hidden>Restart Portal</button>
          <button id="btn-demo-quit" class="btn btn-secondary" type="button" hidden>Quit Launcher</button>
          {% endif %}
          {% endif %}
        </div>
      {% endif %}
      {% if shutdown_enabled %}
        <p id="exit-status" role="status" aria-live="polite" style="margin-top:0.95rem; font-weight:600;"></p>
        <script>
          (() => {
            const btn = document.getElementById("btn-demo-exit");
            const restartBtn = document.getElementById("btn-demo-restart");
            const quitBtn = document.getElementById("btn-demo-quit");
            const msg = document.getElementById("exit-status");
            if (!btn) return;

            async function postRetry(url, maxMs = 3000) {
              const deadline = Date.now() + maxMs;
              while (Date.now() < deadline) {
                try {
                  const res = await fetch(url, { method: "POST", cache: "no-store" });
                  if (res.ok) return await res.json().catch(() => ({}));
                } catch {}
                await new Promise((r) => setTimeout(r, 200));
              }
              throw new Error("Timed out reaching launcher standby endpoint");
            }

            async function waitLiveAndReload() {
              const deadline = Date.now() + 20000;
              while (Date.now() < deadline) {
                try {
                  const res = await fetch("/api/health", { cache: "no-store" });
                  if (res.ok) {
                    window.location.reload();
                    return;
                  }
                } catch {}
                await new Promise((r) => setTimeout(r, 250));
              }
              if (msg) {
                msg.style.color = "#b45309";
                msg.textContent = "Restart triggered — refresh the page if it does not reload automatically.";
              }
            }

            btn.addEventListener("click", async () => {
              btn.disabled = true;
              btn.textContent = "Stopping…";
              let data = {};
              try {
                const res = await fetch("/api/exit", { method: "POST" });
                data = await res.json().catch(() => ({}));
              } catch {}
              const canRestart = Boolean(restartBtn && (data.restart_available !== false && (data.restart_available || btn.dataset.restart === "1")));
              if (canRestart && restartBtn) {
                btn.hidden = true;
                restartBtn.hidden = false;
                restartBtn.disabled = false;
                restartBtn.textContent = "Restart Portal";
                if (quitBtn) {
                  quitBtn.hidden = false;
                  quitBtn.disabled = false;
                }
                if (msg) {
                  msg.style.color = "#b91c1c";
                  msg.textContent = "All BTP3 processes stopped (servers, simulators, and agent). Click Restart Portal to start again, or Quit Launcher to exit.";
                }
              } else if (msg) {
                btn.textContent = "Portal Stopped";
                msg.style.color = "#b91c1c";
                msg.textContent = "All BTP3 processes stopped (servers, simulators, and agent). You may close these browser tabs.";
              }
            });

            if (restartBtn) {
              restartBtn.addEventListener("click", async () => {
                restartBtn.disabled = true;
                restartBtn.textContent = "Restarting Portal…";
                if (quitBtn) quitBtn.disabled = true;
                if (msg) {
                  msg.style.color = "#b45309";
                  msg.textContent = "Restarting all BTP3 services (IDP, Local Authenticator, USB Scan, Demo Sign-in Portal)…";
                }
                try {
                  await postRetry("/api/restart", 4000);
                  await waitLiveAndReload();
                } catch (err) {
                  restartBtn.disabled = false;
                  restartBtn.textContent = "Restart Portal";
                  if (quitBtn) quitBtn.disabled = false;
                  if (msg) {
                    msg.style.color = "#b91c1c";
                    msg.textContent = `Could not restart portal: ${err.message}`;
                  }
                }
              });
            }

            if (quitBtn) {
              quitBtn.addEventListener("click", async () => {
                quitBtn.disabled = true;
                if (restartBtn) restartBtn.disabled = true;
                try {
                  await postRetry("/api/quit", 2000);
                } catch {}
                if (restartBtn) restartBtn.hidden = true;
                quitBtn.hidden = true;
                if (msg) {
                  msg.style.color = "#b91c1c";
                  msg.textContent = "BTP3 launcher exited completely and released all ports. You may close these browser tabs.";
                }
              });
            }
          })();
        </script>
      {% endif %}
    </section>
  </main>
</body>
</html>
"""


class DemoWebsiteRuntime:
    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 8445,
        use_tls: bool = True,
        idp_issuer: str = "https://127.0.0.1:8443",
        client_id: str = "demo-portal-client",
        ca_file: str | None = None,
        certs_dir: str | None = None,
        shutdown_callback=None,
        quit_callback=None,
        restart_enabled: bool = False,
    ):
        self.host = host
        self.port = port
        self.use_tls = use_tls
        self.idp_issuer = idp_issuer.rstrip("/")
        self.client_id = client_id
        self.ca_file = ca_file
        self.certs_dir = certs_dir
        self._shutdown_callback = shutdown_callback
        self._quit_callback = quit_callback
        self._restart_enabled = bool(restart_enabled)
        self._server = None
        self._thread: threading.Thread | None = None

        self.app = Flask(__name__)
        self.app.secret_key = os.urandom(32)
        self._register_routes()

    @property
    def base_url(self) -> str:
        scheme = "https" if self.use_tls else "http"
        return f"{scheme}://{self.host}:{self.port}"

    @property
    def redirect_uri(self) -> str:
        return f"{self.base_url}/callback"

    def _requests_verify(self):
        if self.use_tls and self.ca_file:
            return self.ca_file
        return self.use_tls

    def _register_routes(self) -> None:
        @self.app.get("/api/health")
        def api_health():
            return jsonify({"status": "ok"})

        @self.app.get("/")
        def home():
            import json
            user = session.get("user")
            err = request.args.get("error")
            claims_json = json.dumps(user, indent=2) if user else ""
            return render_template_string(
                RP_TEMPLATE,
                user=user,
                claims_json=claims_json,
                error=err,
                idp_issuer=self.idp_issuer,
                shutdown_enabled=callable(self._shutdown_callback),
                restart_enabled=self._restart_enabled,
            )

        @self.app.post("/api/exit")
        def exit_portal():
            origin = request.headers.get("Origin")
            if origin and origin.rstrip("/") not in {self.base_url.rstrip("/"), request.host_url.rstrip("/")}:
                return jsonify({"error": "cross_origin_forbidden"}), 403
            if not callable(self._shutdown_callback):
                return jsonify({"error": "shutdown_not_configured"}), 404
            threading.Timer(0.15, self._shutdown_callback).start()
            return jsonify({"status": "shutting_down", "restart_available": self._restart_enabled})

        @self.app.post("/api/quit")
        def quit_portal():
            origin = request.headers.get("Origin")
            if origin and origin.rstrip("/") not in {self.base_url.rstrip("/"), request.host_url.rstrip("/")}:
                return jsonify({"error": "cross_origin_forbidden"}), 403
            if not callable(self._quit_callback):
                return jsonify({"error": "quit_not_configured"}), 404
            threading.Timer(0.15, self._quit_callback).start()
            return jsonify({"status": "quitting"})

        @self.app.get("/login")
        def login():
            state = b64url_encode(os.urandom(24))
            nonce = b64url_encode(os.urandom(24))
            code_verifier = b64url_encode(os.urandom(32))
            code_challenge = b64url_encode(hashlib.sha256(code_verifier.encode("ascii")).digest())
            session["oidc"] = {
                "state": state,
                "nonce": nonce,
                "code_verifier": code_verifier,
            }
            params = urlencode(
                {
                    "response_type": "code",
                    "client_id": self.client_id,
                    "redirect_uri": self.redirect_uri,
                    "scope": "openid profile",
                    "state": state,
                    "nonce": nonce,
                    "code_challenge": code_challenge,
                    "code_challenge_method": "S256",
                }
            )
            return redirect(f"{self.idp_issuer}/authorize?{params}")

        @self.app.get("/callback")
        def callback():
            err = request.args.get("error")
            if err:
                return redirect(f"/?{urlencode({'error': err})}")
            code = request.args.get("code", "")
            state = request.args.get("state", "")
            stored = session.pop("oidc", None)
            if not stored or state != stored["state"]:
                return jsonify({"error": "invalid_state"}), 400

            verify_arg = self._requests_verify()
            tok_resp = requests.post(
                f"{self.idp_issuer}/token",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                    "client_id": self.client_id,
                    "code_verifier": stored["code_verifier"],
                },
                verify=verify_arg,
                timeout=10,
            )
            if tok_resp.status_code != 200:
                return jsonify({"error": "token_exchange_failed", "details": tok_resp.text}), 400
            tok_data = tok_resp.json()

            jwks_resp = requests.get(f"{self.idp_issuer}/jwks.json", verify=verify_arg, timeout=10)
            if jwks_resp.status_code != 200:
                return jsonify({"error": "jwks_fetch_failed"}), 400
            try:
                jwks_by_kid = {k["kid"]: k for k in jwks_resp.json()["keys"]}
                _, claims = verify_jwt_es256(tok_data["id_token"], jwks_by_kid)
            except (KeyError, ValueError, SignatureError) as exc:
                return jsonify({"error": "invalid_id_token", "details": str(exc)}), 400

            now = int(time.time())
            if not claims.get("sub"):
                return jsonify({"error": "missing_sub"}), 400
            if claims.get("iss") != self.idp_issuer:
                return jsonify({"error": "invalid_issuer"}), 400
            if claims.get("aud") != self.client_id:
                return jsonify({"error": "invalid_audience"}), 400
            if claims.get("nonce") != stored["nonce"]:
                return jsonify({"error": "invalid_nonce"}), 400
            exp = claims.get("exp")
            if isinstance(exp, bool) or not isinstance(exp, (int, float)) or int(exp) < now:
                return jsonify({"error": "token_expired"}), 400

            session["user"] = claims
            return redirect("/")

        @self.app.post("/logout")
        def logout():
            session.clear()
            return redirect("/")

    def start(self) -> None:
        ssl_ctx = None
        if self.use_tls and self.certs_dir:
            certs = Path(self.certs_dir)
            ssl_ctx = build_tls13_server_context(str(certs / "demo.crt"), str(certs / "demo.key"))
        self._server = make_server(self.host, self.port, self.app, threaded=True, ssl_context=ssl_ctx)
        self._server.block_on_close = False
        if self.port == 0:
            self.port = self._server.server_port
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()


if __name__ == "__main__":
    certs_dir = _PROJECT_ROOT / "data" / "certs"
    if not (certs_dir / "demo.crt").exists():
        scripts_dir = str(_PROJECT_ROOT / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from generate_certs_and_keys import generate_local_pki

        generate_local_pki(certs_dir)
    rt = DemoWebsiteRuntime(
        ca_file=str(certs_dir / "ca.crt"),
        certs_dir=str(certs_dir),
    )
    rt.start()
    print(f"Demo Relying Party listening on {rt.base_url}", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        rt.stop()
