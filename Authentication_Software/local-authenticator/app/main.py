"""Local Authenticator entry point (Chrome Native Messaging host or standalone daemon)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

LA_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = LA_ROOT.parent
SHARED_PY = PROJECT_ROOT / "shared-protocol" / "python"
for _p in (str(SHARED_PY), str(LA_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from btp3_proto._bootstrap import ensure_project_venv

if __name__ == "__main__":
    ensure_project_venv(PROJECT_ROOT)

from la_config import LAConfig
from la_logging import get_logger
from crypto.key_store import KeyStore
from idp_client.websocket_client import LocalAuthenticatorAgent
from native_messaging.extension_messages import validate_extension_message
from native_messaging.host_protocol import read_native_message, write_native_message

logger = get_logger("btp3.la.main")


def run_native_messaging(agent: LocalAuthenticatorAgent) -> None:
    agent.start_background()
    try:
        while True:
            msg = read_native_message()
            if msg is None:
                break
            ok, err = validate_extension_message(msg)
            if not ok:
                write_native_message({"type": "ERROR", "protocol_version": 1, "status": "error", "message": err})
                continue
            mtype = msg["type"]
            if mtype == "GET_AGENT_STATUS":
                write_native_message(
                    {
                        "type": "AGENT_STATUS",
                        "protocol_version": 1,
                        "status": "connected" if agent.wait_connected(timeout=0.5) else "connecting",
                        "lae_key_id": agent.keystore.get_lae_key_id(),
                    }
                )
            elif mtype == "START_DISCOVERY":
                try:
                    res = agent.run_discovery_sync(msg["discovery_session_id"])
                    write_native_message(
                        {
                            "type": "DISCOVERY_STATUS",
                            "protocol_version": 1,
                            **res,
                        }
                    )
                except Exception as exc:
                    logger.error("Discovery failed in native messaging mode: %s", exc)
                    write_native_message(
                        {
                            "type": "DISCOVERY_STATUS",
                            "protocol_version": 1,
                            "status": "error",
                            "count": 0,
                            "message": str(exc),
                        }
                    )
    except Exception as exc:
        logger.error("Native messaging loop terminated: %s", exc)
    finally:
        agent.stop()


def run_daemon(agent: LocalAuthenticatorAgent, discovery_session_id: str | None) -> None:
    agent.start_background()
    if not agent.wait_connected(timeout=10.0):
        logger.error("Could not connect to IDP WSS at %s", agent.config.idp_wss_url)
        return
    res = agent.run_discovery_sync(discovery_session_id)
    logger.info("Initial discovery result: %s", res)
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        agent.stop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BTP3 SRAM-PUF Local Authenticator")
    parser.add_argument("--daemon", action="store_true", help="Run as standalone foreground daemon instead of Native Messaging stdio")
    parser.add_argument("--discovery-session-id", help="Optional discovery_session_id to report in daemon mode")
    parser.add_argument("--port", action="append", default=[], help="Explicit serial/PTY port (repeatable)")
    parser.add_argument("--wss-url", help="Override IDP WSS URL")
    parser.add_argument("--idp-url", help="Override IDP HTTP/HTTPS issuer URL")
    parser.add_argument("--keystore", help="Override keystore JSON path")
    parser.add_argument("--ca-file", help="Override CA certificate file")
    parser.add_argument("--no-tls", action="store_true", help="Disable TLS (test/dev only)")
    # Chrome passes the caller extension origin (e.g. chrome-extension://<id>/) as argv[1];
    # parse_known_args prevents crashing when spawned via Chrome Native Messaging.
    args, _unknown = parser.parse_known_args(argv)

    cfg = LAConfig()
    if args.port:
        cfg.explicit_serial_ports = args.port
    if args.wss_url:
        cfg.idp_wss_url = args.wss_url
    if args.idp_url:
        cfg.idp_http_url = args.idp_url
    if args.keystore:
        cfg.keystore_path = args.keystore
    if args.ca_file:
        cfg.ca_file = args.ca_file
    if args.no_tls:
        cfg.use_tls = False

    ks = KeyStore(cfg.keystore_path, use_os_keychain=cfg.use_os_keychain)
    agent = LocalAuthenticatorAgent(cfg, ks)
    if args.daemon:
        run_daemon(agent, args.discovery_session_id)
    else:
        run_native_messaging(agent)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
