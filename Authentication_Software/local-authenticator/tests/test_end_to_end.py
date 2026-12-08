"""Full End-to-End Integration Test:
Demo Website (HTTPS) <-> IDP (HTTPS + TLS 1.3 WSS) <-> Local Authenticator <-> Compiled C ESP32 Simulator (PTY)
including SRAM-PUF noisy key reconstruction, credential revocation, and PUF failure handling.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

ROOT = Path(__file__).resolve().parents[2]
for p in (
    ROOT / "demo-website",
    ROOT / "scripts",
    ROOT / "local-authenticator",
    ROOT / "shared-protocol" / "python",
    ROOT / "idp-server",
):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from demo_rp import DemoWebsiteRuntime
from app.config import IDPConfig
from app.server import IDPServerRuntime
from la_config import LAConfig
from btp3_proto.puf_fe import PUF_SRAM_BYTES, puf_enroll
from btp3_proto.signatures import b64url_encode, public_key_from_pem, public_key_to_raw, sign_p256_raw
from crypto.key_store import KeyStore
from generate_certs_and_keys import generate_local_pki
from idp_client.websocket_client import LocalAuthenticatorAgent


class TestEndToEndFlow(unittest.TestCase):
    def test_full_tls13_hpke_puf_oidc_flow_and_revocation(self):
        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        self.assertTrue(sim_bin.exists(), "Compiled esp32_sim missing")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()

            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )

            # Enroll user, PUF device (with 15% SRAM bit noise!), LAE key, and Host pairing
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Integration Test Host",
                lae_key_id=lae_kid,
            )

            active_kid = idp.keys.active_challenge_kid
            idp_pk = public_key_from_pem(
                idp.keys.get_challenge_public_keys()[active_kid]["public_key_pem"].encode("ascii")
            )
            ks.pin_idp_public_key(active_kid, idp_pk)

            user = idp.db.create_user("Alice PUF User")
            cred_id = "cred_e2e_esp32_01"
            sram_ref = os.urandom(PUF_SRAM_BYTES)
            # Inject 1 bit flip per 5-bit block (20% noisy SRAM BER!)
            noise_mask = bytearray(PUF_SRAM_BYTES)
            for bit in range(0, PUF_SRAM_BYTES * 8, 5):
                noise_mask[bit >> 3] ^= 1 << (bit & 7)
            secret = os.urandom(32)
            puf_res = puf_enroll(sram_ref, cred_id.encode("utf-8"), key_version=1, secret_override=secret)

            # Proof-of-possession enrollment test via IDP HTTP API
            nonce_resp = requests.post(f"{idp_cfg.issuer}/api/enrollment/nonce", verify=ca_file, timeout=5).json()
            from btp3_proto.signatures import private_key_from_scalar
            dev_sk_enroll = private_key_from_scalar(
                __import__("btp3_proto.puf_fe", fromlist=["kdf_derive_device_scalar"]).kdf_derive_device_scalar(
                    secret, cred_id.encode("utf-8"), 1
                )
            )
            pop_sig = sign_p256_raw(dev_sk_enroll, f"BTP3-ENROLL-DEVICE-V1|{nonce_resp['nonce']}".encode("utf-8"))
            en_resp = requests.post(
                f"{idp_cfg.issuer}/api/credentials/enroll",
                json={
                    "user_id": user["user_id"],
                    "credential_id": cred_id,
                    "device_public_key": b64url_encode(puf_res.device_public_key_raw),
                    "device_label": "ESP32-D0WDQ6 Lab Unit",
                    "nonce_id": nonce_resp["nonce_id"],
                    "pop_signature": b64url_encode(pop_sig),
                },
                verify=ca_file,
                timeout=5,
            )
            self.assertEqual(en_resp.status_code, 201)

            host_kid, host_pub = ks.create_host_key_for_credential(cred_id)
            idp.db.create_host_pairing(
                credential_id=cred_id,
                lae_key_id=lae_kid,
                host_public_key_b64=b64url_encode(host_pub),
                host_key_id=host_kid,
            )

            sim_env = tmp_p / "sim.env"
            sim_env.write_text(
                "\n".join(
                    [
                        f"credential_id={cred_id}",
                        f"host_key_id={host_kid}",
                        f"idp_kid={active_kid}",
                        f"sram_ref_hex={sram_ref.hex()}",
                        f"noise_mask_hex={bytes(noise_mask).hex()}",
                        f"secret_hex={secret.hex()}",
                        f"host_pub_hex={host_pub.hex()}",
                        f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}",
                    ]
                ),
                encoding="utf-8",
            )

            sim_proc = subprocess.Popen([str(sim_bin), str(sim_env)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            agent = None
            try:
                pty_port = sim_proc.stdout.readline().strip().replace("PTY_PORT=", "")
                la_cfg.explicit_serial_ports = [pty_port]
                agent = LocalAuthenticatorAgent(la_cfg, ks)
                agent.start_background()
                self.assertTrue(agent.wait_connected(timeout=5.0))

                # 1. Browser session clicks "Sign in with PUF" on Demo Website
                sess = requests.Session()
                sess.verify = ca_file
                auth_redir = sess.get(f"{demo.base_url}/login", allow_redirects=False, timeout=5)
                self.assertEqual(auth_redir.status_code, 302)

                idp_redir = sess.get(auth_redir.headers["Location"], allow_redirects=False, timeout=5)
                self.assertEqual(idp_redir.status_code, 302)
                dsid = parse_qs(urlparse(idp_redir.headers["Location"]).query)["discovery_session_id"][0]

                # 2. Local Authenticator discovers C simulator & sends DISCOVERY_PROOF over TLS 1.3 WSS
                disc = agent.run_discovery_sync(dsid)
                self.assertEqual(disc["count"], 1)

                # Wait briefly for IDP to process DISCOVERY_PROOF
                choices = []
                for _ in range(20):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "discovered":
                        choices = st["choices"]
                        break
                    time.sleep(0.1)
                self.assertEqual(len(choices), 1)
                # Ensure raw credential_id is NOT exposed to browser UI
                self.assertNotIn("credential_id", choices[0])
                self.assertEqual(choices[0]["display_name"], "Alice PUF User")

                # 3. User confirms choice -> IDP issues HPKE challenge -> LA -> C ESP32 -> IDP -> OIDC code
                sel = sess.post(
                    f"{idp_cfg.issuer}/api/discovery/{dsid}/select",
                    json={"choice_id": choices[0]["choice_id"]},
                    timeout=5,
                )
                self.assertEqual(sel.status_code, 200)

                redirect_url = None
                for _ in range(40):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "completed":
                        redirect_url = st["redirect_url"]
                        break
                    time.sleep(0.1)
                self.assertIsNotNone(redirect_url)

                # 4. Browser follows redirect back to Demo Website /callback -> token exchange + JWKS ES256 verification
                cb_resp = sess.get(redirect_url, allow_redirects=True, timeout=5)
                self.assertEqual(cb_resp.status_code, 200)
                self.assertIn("Alice PUF User", cb_resp.text)
                self.assertIn("puf", cb_resp.text)

                # 5. Revoke credential -> subsequent login discovery must reject/hide credential with No device found
                rev = sess.post(
                    f"{idp_cfg.issuer}/api/credentials/{cred_id}/status",
                    json={"status": "revoked"},
                    timeout=5,
                )
                self.assertEqual(rev.status_code, 200)
                # Revocation must immediately drop live_connected without waiting for a probe
                creds_after = sess.get(f"{idp_cfg.issuer}/api/credentials", timeout=5).json()["credentials"]
                self.assertFalse(next(c for c in creds_after if c["credential_id"] == cred_id)["live_connected"])

                r2 = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid2 = parse_qs(urlparse(r2.url).query)["discovery_session_id"][0]
                agent.run_discovery_sync(dsid2)
                st2 = {}
                for _ in range(20):
                    st2 = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid2}/status", timeout=5).json()
                    if st2["status"] == "discovered":
                        break
                    time.sleep(0.05)
                self.assertEqual(st2["status"], "discovered")
                self.assertEqual(st2["choices"], [])
                self.assertIn("No device found", st2.get("error_message") or "")
            finally:
                try:
                    if agent:
                        agent.stop()
                finally:
                    sim_proc.terminate()
                    sim_proc.wait(timeout=3)
                    if sim_proc.stdout:
                        sim_proc.stdout.close()
                    if sim_proc.stderr:
                        sim_proc.stderr.close()
                    demo.stop()
                    idp.stop()

    def test_no_device_found_and_zero_hardware_startup(self):
        from unittest import mock
        import run_demo

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="hardware",
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
                disable_serial_scan=True,
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="No-Device Test Host",
                lae_key_id=lae_kid,
            )
            active_kid = idp.keys.active_challenge_kid
            idp_pk = public_key_from_pem(
                idp.keys.get_challenge_public_keys()[active_kid]["public_key_pem"].encode("ascii")
            )
            ks.pin_idp_public_key(active_kid, idp_pk)

            # Hardware setup with 0 connected ESP32s must not raise/crash
            with mock.patch("run_demo.discover_esp32_devices", return_value=[]):
                hw = run_demo._setup_hardware_devices(
                    idp=idp,
                    ks=ks,
                    la_cfg=la_cfg,
                    lae_kid=lae_kid,
                    idp_pk=idp_pk,
                    active_kid=active_kid,
                    explicit_port=None,
                    credential_id=None,
                    force_enroll=False,
                )
            self.assertEqual(hw, [])

            agent = LocalAuthenticatorAgent(la_cfg, ks)
            agent.start_background()
            try:
                self.assertTrue(agent.wait_connected(timeout=5.0))
                sess = requests.Session()
                sess.verify = ca_file
                r = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid = parse_qs(urlparse(r.url).query)["discovery_session_id"][0]

                trig = sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)
                self.assertEqual(trig.status_code, 200)
                self.assertGreaterEqual(trig.json()["triggered"], 1)

                st = {}
                for _ in range(30):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "discovered":
                        break
                    time.sleep(0.05)
                self.assertEqual(st["status"], "discovered")
                self.assertEqual(st["choices"], [])
                self.assertIn("No device found", st.get("error_message") or "")
            finally:
                agent.stop()
                demo.stop()
                idp.stop()

    def test_multiple_esp32_selection_and_pairing_revocation(self):
        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Multi-ESP Host",
                lae_key_id=lae_kid,
            )
            active_kid = idp.keys.active_challenge_kid
            idp_pk = public_key_from_pem(
                idp.keys.get_challenge_public_keys()[active_kid]["public_key_pem"].encode("ascii")
            )
            ks.pin_idp_public_key(active_kid, idp_pk)

            specs = [
                ("cred_e2e_multi_01", "Alice Multi #1", "ESP32 Unit #1"),
                ("cred_e2e_multi_02", "Bob Multi #2", "ESP32 Unit #2"),
            ]
            host_kids: dict[str, str] = {}
            sim_procs: list[subprocess.Popen[str]] = []
            pty_ports: list[str] = []
            agent = None
            try:
                for cred_id, uname, dev_label in specs:
                    user = idp.db.create_user(uname)
                    sram_ref = os.urandom(PUF_SRAM_BYTES)
                    secret = os.urandom(32)
                    puf_res = puf_enroll(sram_ref, cred_id.encode("utf-8"), key_version=1, secret_override=secret)
                    idp.db.create_credential(
                        user_id=user["user_id"],
                        device_public_key_b64=b64url_encode(puf_res.device_public_key_raw),
                        device_label=dev_label,
                        credential_id=cred_id,
                    )
                    hkid, hpub = ks.create_host_key_for_credential(cred_id)
                    host_kids[cred_id] = hkid
                    idp.db.create_host_pairing(
                        credential_id=cred_id,
                        lae_key_id=lae_kid,
                        host_public_key_b64=b64url_encode(hpub),
                        host_key_id=hkid,
                    )
                    env_p = tmp_p / f"{cred_id}.env"
                    env_p.write_text(
                        "\n".join(
                            [
                                f"credential_id={cred_id}",
                                f"host_key_id={hkid}",
                                f"idp_kid={active_kid}",
                                f"sram_ref_hex={sram_ref.hex()}",
                                f"secret_hex={secret.hex()}",
                                f"host_pub_hex={hpub.hex()}",
                                f"idp_pub_hex={public_key_to_raw(idp_pk).hex()}",
                            ]
                        ),
                        encoding="utf-8",
                    )
                    proc = subprocess.Popen([str(sim_bin), str(env_p)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    sim_procs.append(proc)
                    pty_ports.append(proc.stdout.readline().strip().replace("PTY_PORT=", ""))

                la_cfg.explicit_serial_ports = pty_ports
                agent = LocalAuthenticatorAgent(la_cfg, ks)
                agent.start_background()
                self.assertTrue(agent.wait_connected(timeout=5.0))

                sess = requests.Session()
                sess.verify = ca_file
                r = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid = parse_qs(urlparse(r.url).query)["discovery_session_id"][0]
                sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)

                choices = []
                for _ in range(30):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "discovered":
                        choices = st["choices"]
                        break
                    time.sleep(0.05)

                self.assertEqual(len(choices), 2)
                self.assertEqual({c["display_name"] for c in choices}, {"Alice Multi #1", "Bob Multi #2"})
                self.assertEqual(len({c["port"] for c in choices if c.get("port")}), 2)

                # User explicitly chooses Bob (#2)
                bob_choice = next(c for c in choices if c["display_name"] == "Bob Multi #2")
                sel = sess.post(
                    f"{idp_cfg.issuer}/api/discovery/{dsid}/select",
                    json={"choice_id": bob_choice["choice_id"]},
                    timeout=5,
                )
                self.assertEqual(sel.status_code, 200)
                redir = None
                for _ in range(40):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "completed":
                        redir = st["redirect_url"]
                        break
                    time.sleep(0.05)
                self.assertIsNotNone(redir)
                cb = sess.get(redir, allow_redirects=True, timeout=5)
                self.assertIn("Bob Multi #2", cb.text)

                # Revoking Bob's host pairing must immediately drop Bob's live_connected and remove Bob from login choices
                rev_p = sess.post(
                    f"{idp_cfg.issuer}/api/pairings/{host_kids['cred_e2e_multi_02']}/status",
                    json={"status": "revoked"},
                    timeout=5,
                )
                self.assertEqual(rev_p.status_code, 200)
                creds_live = {
                    c["credential_id"]: c["live_connected"]
                    for c in sess.get(f"{idp_cfg.issuer}/api/credentials", timeout=5).json()["credentials"]
                }
                self.assertFalse(creds_live["cred_e2e_multi_02"])
                self.assertTrue(creds_live["cred_e2e_multi_01"])

                r2 = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid2 = parse_qs(urlparse(r2.url).query)["discovery_session_id"][0]
                sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid2}/demo-discover", timeout=5)
                choices2 = []
                for _ in range(30):
                    st2 = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid2}/status", timeout=5).json()
                    if st2["status"] == "discovered":
                        choices2 = st2["choices"]
                        break
                    time.sleep(0.05)
                self.assertEqual(len(choices2), 1)
                self.assertEqual(choices2[0]["display_name"], "Alice Multi #1")
            finally:
                try:
                    if agent:
                        agent.stop()
                finally:
                    for proc in sim_procs:
                        proc.terminate()
                        proc.wait(timeout=3)
                        if proc.stdout:
                            proc.stdout.close()
                        if proc.stderr:
                            proc.stderr.close()
                    demo.stop()
                    idp.stop()

    def test_registration_portal_and_two_unprovisioned_esp32s(self):
        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="simulator",
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Registration Portal Host",
                lae_key_id=lae_kid,
            )
            active_kid = idp.keys.active_challenge_kid
            idp_pk = public_key_from_pem(
                idp.keys.get_challenge_public_keys()[active_kid]["public_key_pem"].encode("ascii")
            )
            ks.pin_idp_public_key(active_kid, idp_pk)

            sim_procs: list[subprocess.Popen[str]] = []
            pty_ports: list[str] = []
            agent = None
            try:
                for idx in (1, 2):
                    env_p = tmp_p / f"blank_{idx}.env"
                    env_p.write_text(
                        "\n".join(
                            [
                                "credential_id=cred_esp32_unprovisioned",
                                f"sram_ref_hex={os.urandom(PUF_SRAM_BYTES).hex()}",
                            ]
                        ),
                        encoding="utf-8",
                    )
                    proc = subprocess.Popen([str(sim_bin), str(env_p)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    sim_procs.append(proc)
                    pty_ports.append(proc.stdout.readline().strip().replace("PTY_PORT=", ""))

                la_cfg.explicit_serial_ports = pty_ports
                agent = LocalAuthenticatorAgent(la_cfg, ks)
                agent.start_background()
                self.assertTrue(agent.wait_connected(timeout=5.0))

                sess = requests.Session()
                sess.verify = ca_file

                # 1. Probe sees 2 unprovisioned ESP32 devices
                probe1 = sess.post(f"{idp_cfg.issuer}/api/devices/probe", json={}, timeout=5).json()
                self.assertEqual(len(probe1["scanned_devices"]), 2)
                self.assertTrue(all(not d["provisioned"] for d in probe1["scanned_devices"]))

                # 2. Register ESP32 #1 to "Ashay" and ESP32 #2 to "Priya" via /api/devices/enroll-port
                enr1 = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": pty_ports[0], "display_name": "Ashay", "device_label": "Ashay Yellow ESP32"},
                    timeout=10,
                )
                self.assertEqual(enr1.status_code, 201, enr1.text)
                enr1_j = enr1.json()
                self.assertEqual(enr1_j["user"]["display_name"], "Ashay")
                self.assertTrue(enr1_j["puf_fingerprint"])

                enr2 = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": pty_ports[1], "display_name": "Priya", "device_label": "Priya Blue ESP32"},
                    timeout=10,
                )
                self.assertEqual(enr2.status_code, 201, enr2.text)
                enr2_j = enr2.json()
                self.assertEqual(enr2_j["user"]["display_name"], "Priya")
                self.assertNotEqual(enr1_j["puf_fingerprint"], enr2_j["puf_fingerprint"])

                # 3. Re-probe identifies which port/device belongs to Ashay vs Priya
                probe2 = sess.post(f"{idp_cfg.issuer}/api/devices/probe", json={}, timeout=5).json()
                by_port = {d["port"]: d for d in probe2["scanned_devices"]}
                self.assertEqual(by_port[pty_ports[0]]["registered_user"], "Ashay")
                self.assertEqual(by_port[pty_ports[1]]["registered_user"], "Priya")
                self.assertEqual(by_port[pty_ports[0]]["puf_fingerprint"], enr1_j["puf_fingerprint"])
                self.assertEqual(by_port[pty_ports[1]]["puf_fingerprint"], enr2_j["puf_fingerprint"])

                # 4. Login discovery shows both registered users; choosing Priya signs in as Priya
                r = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid = parse_qs(urlparse(r.url).query)["discovery_session_id"][0]
                sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)
                choices = []
                for _ in range(30):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "discovered":
                        choices = st["choices"]
                        break
                    time.sleep(0.05)
                self.assertEqual({c["display_name"] for c in choices}, {"Ashay", "Priya"})
                priya_choice = next(c for c in choices if c["display_name"] == "Priya")
                sel = sess.post(
                    f"{idp_cfg.issuer}/api/discovery/{dsid}/select",
                    json={"choice_id": priya_choice["choice_id"]},
                    timeout=5,
                )
                self.assertEqual(sel.status_code, 200)
                redir = None
                for _ in range(40):
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st["status"] == "completed":
                        redir = st["redirect_url"]
                        break
                    time.sleep(0.05)
                self.assertIsNotNone(redir)
                cb = sess.get(redir, allow_redirects=True, timeout=5)
                self.assertIn("Priya", cb.text)

                # 5. Active registered ESP32 cannot be renamed/overwritten directly; revoking first unlocks it for Rohan
                enr3_locked = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": pty_ports[0], "display_name": "Rohan"},
                    timeout=10,
                )
                self.assertEqual(enr3_locked.status_code, 409)
                self.assertEqual(enr3_locked.json()["error"], "registered_device_locked")

                rev_ashay = sess.post(
                    f"{idp_cfg.issuer}/api/credentials/{enr1_j['credential']['credential_id']}/status",
                    json={"status": "revoked"},
                    timeout=5,
                )
                self.assertEqual(rev_ashay.status_code, 200)

                enr3 = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": pty_ports[0], "display_name": "Rohan"},
                    timeout=10,
                )
                self.assertEqual(enr3.status_code, 201)
                creds_all = {c["credential_id"]: c for c in sess.get(f"{idp_cfg.issuer}/api/credentials", timeout=5).json()["credentials"]}
                self.assertEqual(creds_all[enr1_j["credential"]["credential_id"]]["status"], "revoked")
                self.assertEqual(creds_all[enr3.json()["credential"]["credential_id"]]["status"], "active")
            finally:
                try:
                    if agent:
                        agent.stop()
                finally:
                    for proc in sim_procs:
                        proc.terminate()
                        proc.wait(timeout=3)
                        if proc.stdout:
                            proc.stdout.close()
                        if proc.stderr:
                            proc.stderr.close()
                    demo.stop()
                    idp.stop()

    def test_unified_portal_virtual_manager_spawn_unplug_and_no_device(self):
        from unittest import mock
        import run_demo
        from virtual_manager import VirtualESP32Manager

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="unified",
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Unified Portal Host",
                lae_key_id=lae_kid,
            )
            vm = VirtualESP32Manager(
                root_dir=ROOT,
                data_dir=tmp_p,
                idp=idp,
                ks=ks,
                lae_kid=lae_kid,
            )
            idp.set_virtual_manager(vm)
            agent = LocalAuthenticatorAgent(la_cfg, ks, virtual_ports_provider=vm.list_ports)
            agent.start_background()
            try:
                self.assertTrue(agent.wait_connected(timeout=5.0))
                sess = requests.Session()
                sess.verify = ca_file

                # Ignore any host physical comports during automated virtual test
                with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[]):
                    # 1. Start with 0 devices -> probe sees 0
                    p0 = sess.post(f"{idp_cfg.issuer}/api/devices/probe", json={}, timeout=5).json()
                    self.assertEqual(p0["scanned_devices"], [])

                    # 2. Spawn 1 demo + 1 blank virtual ESP32 right from the portal API
                    r_demo = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "spawn_demo"},
                        timeout=5,
                    )
                    self.assertEqual(r_demo.status_code, 200, r_demo.text)
                    r_blank = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "spawn_blank"},
                        timeout=5,
                    )
                    self.assertEqual(r_blank.status_code, 200, r_blank.text)
                    scanned = r_blank.json()["probe"]["scanned_devices"]
                    self.assertEqual(len(scanned), 2)
                    self.assertTrue(all(d["transport"] == "virtual" for d in scanned))

                    # 3. Unplug all virtual ESP32s -> login discovery immediately shows "No device found"
                    r_clear = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "clear"},
                        timeout=5,
                    )
                    self.assertEqual(r_clear.status_code, 200)
                    self.assertEqual(r_clear.json()["probe"]["scanned_devices"], [])

                    r_login = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                    dsid = parse_qs(urlparse(r_login.url).query)["discovery_session_id"][0]
                    sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)
                    st = {}
                    for _ in range(30):
                        st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                        if st["status"] == "discovered":
                            break
                        time.sleep(0.05)
                    self.assertEqual(st["choices"], [])
                    self.assertIn("No device found", st.get("error_message") or "")

                    # 4. Readiness check + simultaneous window launcher opens all 3 portal URLs at once
                    run_demo._wait_ports_ready("127.0.0.1", [idp_cfg.http_port, demo.port], timeout_s=2.0)
                    urls = [idp_cfg.issuer, f"{idp_cfg.issuer}/register", demo.base_url]
                    with mock.patch("run_demo.subprocess.Popen") as popen_mock, mock.patch("run_demo.webbrowser.open_new_tab") as wb_mock:
                        run_demo._open_portal_windows(urls)
                        if sys.platform == "darwin" and os.path.exists("/usr/bin/open"):
                            popen_mock.assert_called_once()
                            launched_cmd = popen_mock.call_args[0][0]
                            self.assertEqual(launched_cmd[0], "/usr/bin/open")
                            self.assertEqual(launched_cmd[1:], urls)
                        else:
                            self.assertEqual([c[0][0] for c in wb_mock.call_args_list], urls)
            finally:
                vm.clear_all()
                agent.stop()
                demo.stop()
                idp.stop()

    def test_exit_button_and_full_process_shutdown(self):
        import threading
        from virtual_manager import VirtualESP32Manager

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])
            shutdown_ev_idp = threading.Event()
            shutdown_ev_demo = threading.Event()

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="unified",
            )
            idp = IDPServerRuntime(idp_cfg, shutdown_callback=shutdown_ev_idp.set)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
                shutdown_callback=shutdown_ev_demo.set,
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Exit Test Host",
                lae_key_id=lae_kid,
            )
            vm = VirtualESP32Manager(root_dir=ROOT, data_dir=tmp_p, idp=idp, ks=ks, lae_kid=lae_kid)
            idp.set_virtual_manager(vm)
            agent = LocalAuthenticatorAgent(la_cfg, ks, virtual_ports_provider=vm.list_ports)
            agent.start_background()
            try:
                self.assertTrue(agent.wait_connected(timeout=5.0))
                vm.spawn_demo()
                slot_proc = next(iter(vm._slots.values())).proc
                self.assertIsNone(slot_proc.poll())

                sess = requests.Session()
                sess.verify = ca_file

                # Exit button appears across Control Portal, Register Portal, Login page, and Demo Website
                self.assertIn("btn-exit-portal", sess.get(f"{idp_cfg.issuer}/", timeout=5).text)
                self.assertIn("btn-exit-portal", sess.get(f"{idp_cfg.issuer}/register", timeout=5).text)
                login_page_resp = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                self.assertIn("btn-exit-portal", login_page_resp.text)
                self.assertIn("btn-demo-exit", sess.get(f"{demo.base_url}/", timeout=5).text)

                # Clicking Exit on Demo Website triggers clean full-stack shutdown signal
                resp_demo = sess.post(f"{demo.base_url}/api/exit", timeout=5)
                self.assertEqual(resp_demo.status_code, 200)
                self.assertTrue(shutdown_ev_demo.wait(timeout=2.0))

                # Clicking Exit on IDP Portal triggers clean shutdown signal & vm.clear_all terminates simulator PID
                resp_idp = sess.post(f"{idp_cfg.issuer}/api/shutdown", json={}, timeout=5)
                self.assertEqual(resp_idp.status_code, 200)
                self.assertTrue(shutdown_ev_idp.wait(timeout=2.0))

                vm.clear_all()
                self.assertIsNotNone(slot_proc.poll())
                self.assertEqual(vm.list_devices(), [])
            finally:
                vm.clear_all()
                agent.stop()
                demo.stop()
                idp.stop()

    def test_unresponsive_usb_port_diagnostics_reported(self):
        from unittest import mock
        from btp3_proto.serial_frame import FrameError

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])
            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(tmp_p / "certs"),
            )
            demo.start()
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Acme Research Portal",
                redirect_uris=[demo.redirect_uri],
            )
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
                serial_timeout=0.3,
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Diag Test Host",
                lae_key_id=lae_kid,
            )

            def _bad_transport(*_):
                raise FrameError("Timeout waiting for BTP3 magic")

            fake_port = mock.MagicMock(
                device="/dev/cu.usbserial-nonbtp3",
                description="CP2102 USB to UART Bridge Controller",
                vid=0x10C4,
                pid=0xEA60,
                serial_number="0001",
            )
            agent = LocalAuthenticatorAgent(la_cfg, ks, transport_factory=_bad_transport)
            agent.start_background()
            try:
                self.assertTrue(agent.wait_connected(timeout=5.0))
                sess = requests.Session()
                sess.verify = ca_file
                with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[fake_port]):
                    probe = sess.post(f"{idp_cfg.issuer}/api/devices/probe", json={}, timeout=5).json()
                    self.assertEqual(probe["scanned_devices"], [])
                    self.assertEqual(len(probe["unresponsive_ports"]), 1)
                    u = probe["unresponsive_ports"][0]
                    self.assertEqual(u["port"], "/dev/cu.usbserial-nonbtp3")
                    self.assertEqual(u["vid"], "0x10c4")
                    self.assertIn("BTP3 firmware did not respond", u["diagnosis"])

                    r_login = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                    dsid = parse_qs(urlparse(r_login.url).query)["discovery_session_id"][0]
                    sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)
                    st = {}
                    for _ in range(30):
                        st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                        if st["status"] == "discovered":
                            break
                        time.sleep(0.05)
                    self.assertIn("No device found", st.get("error_message") or "")
                    self.assertIn("/dev/cu.usbserial-nonbtp3", st.get("error_message") or "")
            finally:
                agent.stop()
                demo.stop()
                idp.stop()

    def test_stop_standby_and_restart_lifecycle(self):
        import argparse
        import socket
        import threading
        from unittest import mock
        import run_demo

        def _free_port() -> int:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return int(s.getsockname()[1])

        p_idp, p_wss, p_demo = _free_port(), _free_port(), _free_port()
        idp_url = f"http://127.0.0.1:{p_idp}"
        demo_url = f"http://127.0.0.1:{p_demo}"

        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            certs = generate_local_pki(tp / "certs")
            args = argparse.Namespace(
                browser_http=True,
                browser_https=False,
                no_browser=True,
                hardware=False,
                sim_count=1,
                sim_unprovisioned=0,
                port=None,
                credential_id=None,
                force_enroll=False,
                exit_on_stop=False,
            )

            errors: list[Exception] = []

            def _supervisor():
                try:
                    cycle = 0
                    while True:
                        action, (bidp, _bwss, bdemo) = run_demo._run_portal_cycle(
                            args,
                            data_dir=tp,
                            certs=certs,
                            browser_tls=False,
                            open_browser=False,
                            restart_enabled=True,
                            idp_http_port=p_idp,
                            idp_wss_port=p_wss,
                            demo_port=p_demo,
                            retry_bind=(cycle > 0),
                        )
                        if action in ("error", "quit"):
                            break
                        nxt = run_demo._run_standby_wait(
                            idp_port=bidp,
                            demo_port=bdemo,
                            browser_tls=False,
                            certs_dir=tp / "certs",
                        )
                        if nxt != "restart":
                            break
                        cycle += 1
                except Exception as exc:
                    errors.append(exc)

            with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[]):
                sup_thread = threading.Thread(target=_supervisor, daemon=True)
                sup_thread.start()

                sess = requests.Session()
                # 1. Wait for live cycle 0
                for _ in range(80):
                    try:
                        if sess.get(f"{idp_url}/health", timeout=1).status_code == 200 and sess.get(f"{demo_url}/api/health", timeout=1).status_code == 200:
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)

                admin_html = sess.get(f"{idp_url}/", timeout=5).text
                self.assertIn("btn-restart-portal", admin_html)
                self.assertIn("btn-quit-portal", admin_html)
                reg_html = sess.get(f"{idp_url}/register", timeout=5).text
                self.assertIn("btn-restart-portal", reg_html)
                demo_html = sess.get(f"{demo_url}/", timeout=5).text
                self.assertIn("btn-demo-restart", demo_html)
                self.assertIn("btn-demo-quit", demo_html)

                probe0 = sess.post(f"{idp_url}/api/devices/probe", json={}, timeout=5).json()
                self.assertEqual(len(probe0["scanned_devices"]), 1)

                # 2. Click Stop/Exit -> stops live services and enters Standby cleanly
                shut_res = sess.post(f"{idp_url}/api/shutdown", json={}, timeout=5)
                self.assertEqual(shut_res.status_code, 200)
                self.assertTrue(shut_res.json().get("restart_available"))

                standby_ok = False
                for _ in range(80):
                    try:
                        hr = sess.get(f"{idp_url}/health", timeout=1)
                        if hr.status_code == 503 and hr.json().get("status") == "stopped":
                            standby_ok = True
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)
                self.assertTrue(standby_ok, "Standby did not become active after shutdown")

                stopped_probe = sess.post(f"{idp_url}/api/devices/probe", json={}, timeout=5)
                self.assertEqual(stopped_probe.status_code, 503)
                self.assertEqual(stopped_probe.json().get("error"), "portal_stopped")
                standby_page = sess.get(f"{idp_url}/", timeout=5).text
                self.assertIn("btn-restart-portal", standby_page)
                self.assertIn("Restart Portal", standby_page)

                # 3. Click Restart Portal from Demo Website origin -> brings all services back up on same ports
                for _ in range(40):
                    try:
                        rr = sess.post(f"{demo_url}/api/restart", timeout=2)
                        if rr.status_code == 200:
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)

                restarted_ok = False
                for _ in range(100):
                    try:
                        if (
                            sess.get(f"{idp_url}/health", timeout=1).status_code == 200
                            and sess.get(f"{demo_url}/api/health", timeout=1).status_code == 200
                        ):
                            restarted_ok = True
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)
                self.assertTrue(restarted_ok, "Portal failed to come back online after Restart")

                probe1 = sess.post(f"{idp_url}/api/devices/probe", json={}, timeout=5).json()
                self.assertEqual(len(probe1["scanned_devices"]), 1)

                # 4. Quit launcher completely -> exits supervisor cleanly
                quit_res = sess.post(f"{idp_url}/api/quit", json={}, timeout=5)
                self.assertEqual(quit_res.status_code, 200)
                sup_thread.join(timeout=8.0)
                self.assertFalse(sup_thread.is_alive())
                self.assertEqual(errors, [])

    def test_persistent_cache_add_delete_and_state_across_restart(self):
        import argparse
        import json
        import socket
        import threading
        from unittest import mock
        import run_demo

        def _free_port() -> int:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return int(s.getsockname()[1])

        p_idp, p_wss, p_demo = _free_port(), _free_port(), _free_port()
        idp_url = f"http://127.0.0.1:{p_idp}"
        demo_url = f"http://127.0.0.1:{p_demo}"

        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            certs = generate_local_pki(tp / "certs")
            args = argparse.Namespace(
                browser_http=True,
                browser_https=False,
                no_browser=True,
                hardware=False,
                sim_count=0,
                sim_unprovisioned=0,
                port=None,
                credential_id=None,
                force_enroll=False,
                exit_on_stop=False,
            )

            errors: list[Exception] = []

            def _run_supervisor():
                try:
                    cycle = 0
                    while True:
                        action, (bidp, _bwss, bdemo) = run_demo._run_portal_cycle(
                            args,
                            data_dir=tp,
                            certs=certs,
                            browser_tls=False,
                            open_browser=False,
                            restart_enabled=True,
                            idp_http_port=p_idp,
                            idp_wss_port=p_wss,
                            demo_port=p_demo,
                            retry_bind=(cycle > 0),
                        )
                        if action in ("error", "quit"):
                            break
                        nxt = run_demo._run_standby_wait(
                            idp_port=bidp,
                            demo_port=bdemo,
                            browser_tls=False,
                            certs_dir=tp / "certs",
                        )
                        if nxt != "restart":
                            break
                        cycle += 1
                except Exception as exc:
                    errors.append(exc)

            def _wait_live():
                s = requests.Session()
                for _ in range(100):
                    try:
                        if (
                            s.get(f"{idp_url}/health", timeout=1).status_code == 200
                            and s.get(f"{demo_url}/api/health", timeout=1).status_code == 200
                        ):
                            return s
                    except Exception:
                        pass
                    time.sleep(0.05)
                self.fail("Portal did not become healthy in time")

            def _stop_and_restart(s: requests.Session):
                self.assertEqual(s.post(f"{idp_url}/api/shutdown", json={}, timeout=5).status_code, 200)
                for _ in range(80):
                    try:
                        if s.get(f"{idp_url}/health", timeout=1).status_code == 503:
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)
                snap_file = tp / "system_state.json"
                self.assertTrue(snap_file.exists())
                for _ in range(40):
                    try:
                        if s.post(f"{idp_url}/api/restart", json={}, timeout=2).status_code == 200:
                            break
                    except Exception:
                        pass
                    time.sleep(0.05)
                return _wait_live()

            with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[]):
                t = threading.Thread(target=_run_supervisor, daemon=True)
                t.start()
                try:
                    sess = _wait_live()

                    # 1. Spawn a blank virtual ESP32 and register it under Ashay / bot1
                    sp = sess.post(f"{idp_url}/api/virtual-devices", json={"action": "spawn_blank"}, timeout=5).json()
                    blank_port = sp["device"]["port"]
                    enr = sess.post(
                        f"{idp_url}/api/devices/enroll-port",
                        json={"port": blank_port, "display_name": "Ashay", "device_label": "bot1"},
                        timeout=5,
                    )
                    self.assertEqual(enr.status_code, 201, enr.text)
                    cred_id = enr.json()["credential"]["credential_id"]

                    # 2. Manually add a second cache entry via /api/cache
                    add_c = sess.post(
                        f"{idp_url}/api/cache",
                        json={"owner_name": "Neha", "device_number": "esp-lab-2"},
                        timeout=5,
                    )
                    self.assertEqual(add_c.status_code, 201, add_c.text)
                    neha_cache_id = add_c.json()["entry"]["cache_id"]

                    c0 = sess.get(f"{idp_url}/api/cache", timeout=5).json()
                    self.assertEqual({e["device_number"] for e in c0["entries"]}, {"bot1", "esp-lab-2"})

                    # 3. Stop -> Standby -> Restart -> verify bot1 identity, helper data, virtual slot & cache all survived!
                    sess = _stop_and_restart(sess)
                    snap = json.loads((tp / "system_state.json").read_text(encoding="utf-8"))
                    self.assertIn("bot1", {e["device_number"] for e in snap["cached_devices"]})
                    self.assertEqual(len(snap["system_state"].get("virtual_slots", [])), 1)

                    probe_after = sess.post(f"{idp_url}/api/devices/probe", json={}, timeout=5).json()
                    self.assertEqual(len(probe_after["scanned_devices"]), 1)
                    sc = probe_after["scanned_devices"][0]
                    self.assertEqual(sc["credential_id"], cred_id)
                    self.assertEqual(sc["registered_user"], "Ashay")
                    self.assertIn("bot1", sc["device_label"])

                    # 4. Authenticate directly after restart without re-registering!
                    r_login = sess.get(f"{demo_url}/login", allow_redirects=True, timeout=5)
                    dsid = parse_qs(urlparse(r_login.url).query)["discovery_session_id"][0]
                    sess.post(f"{idp_url}/api/discovery/{dsid}/demo-discover", timeout=5)
                    st = {}
                    for _ in range(30):
                        st = sess.get(f"{idp_url}/api/discovery/{dsid}/status", timeout=5).json()
                        if st["status"] == "discovered":
                            break
                        time.sleep(0.05)
                    self.assertEqual(len(st["choices"]), 1)
                    self.assertEqual(st["choices"][0]["display_name"], "Ashay")
                    self.assertIn("bot1", st["choices"][0]["device_label"])
                    sel = sess.post(
                        f"{idp_url}/api/discovery/{dsid}/select",
                        json={"choice_id": st["choices"][0]["choice_id"]},
                        timeout=5,
                    )
                    self.assertEqual(sel.status_code, 200)
                    for _ in range(40):
                        st2 = sess.get(f"{idp_url}/api/discovery/{dsid}/status", timeout=5).json()
                        if st2["status"] == "completed":
                            break
                        time.sleep(0.05)
                    self.assertEqual(st2["status"], "completed")
                    cb = sess.get(st2["redirect_url"], timeout=5)
                    self.assertEqual(cb.status_code, 200)
                    self.assertIn("Ashay", cb.text)

                    # 5. Delete Neha from cache & delete Ashay/bot1 credential -> Stop & Restart -> deletions persist!
                    del_neha = sess.delete(f"{idp_url}/api/cache/{neha_cache_id}", timeout=5)
                    self.assertEqual(del_neha.status_code, 200)
                    del_ashay = sess.delete(f"{idp_url}/api/credentials/{cred_id}", timeout=5)
                    self.assertEqual(del_ashay.status_code, 200)

                    sess = _stop_and_restart(sess)
                    c1 = sess.get(f"{idp_url}/api/cache", timeout=5).json()
                    self.assertEqual(c1["entries"], [])
                    creds_after = sess.get(f"{idp_url}/api/credentials", timeout=5).json()
                    self.assertEqual(creds_after["credentials"], [])
                    probe_empty = sess.post(f"{idp_url}/api/devices/probe", json={}, timeout=5).json()
                    self.assertEqual(probe_empty["scanned_devices"], [])

                    sess.post(f"{idp_url}/api/quit", json={}, timeout=5)
                    t.join(timeout=8.0)
                    self.assertFalse(t.is_alive())
                    self.assertEqual(errors, [])
                finally:
                    if t.is_alive():
                        try:
                            requests.post(f"{idp_url}/api/quit", json={}, timeout=2)
                        except Exception:
                            pass
                        t.join(timeout=5.0)

    def test_multiple_virtual_esps_with_distinct_device_ids(self):
        from unittest import mock
        from virtual_manager import VirtualESP32Manager

        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            certs = generate_local_pki(tmp_p / "certs")
            ca_file = str(certs["ca_cert"])
            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(tmp_p / "idp.sqlite3"),
                keys_dir=str(tmp_p / "keys"),
                certs_dir=str(tmp_p / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="unified",
            )
            idp = IDPServerRuntime(idp_cfg)
            idp.start()
            la_cfg = LAConfig(
                idp_wss_url=idp_cfg.wss_url,
                idp_http_url=idp_cfg.issuer,
                ca_file=ca_file,
                use_tls=True,
                keystore_path=str(tmp_p / "la_ks.json"),
            )
            ks = KeyStore(la_cfg.keystore_path)
            lae_kid, lae_pub = ks.ensure_lae_keypair()
            idp.db.register_authenticator_instance(
                lae_public_key_b64=b64url_encode(lae_pub),
                label="Multi Virtual ID Test",
                lae_key_id=lae_kid,
            )
            vm = VirtualESP32Manager(root_dir=ROOT, data_dir=tmp_p, idp=idp, ks=ks, lae_kid=lae_kid)
            idp.set_virtual_manager(vm)
            agent = LocalAuthenticatorAgent(la_cfg, ks, virtual_ports_provider=vm.list_ports)
            agent.start_background()
            try:
                self.assertTrue(agent.wait_connected(timeout=5.0))
                sess = requests.Session()
                sess.verify = ca_file
                with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[]):
                    # 1. Batch-spawn 3 provisioned virtual ESP32s with custom prefix "sensor"
                    r1 = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={
                            "action": "spawn_custom",
                            "device_id": "sensor",
                            "count": 3,
                            "owner_name": "Ashay",
                            "device_label": "Sensor Node",
                            "provisioned": True,
                        },
                        timeout=6,
                    )
                    self.assertEqual(r1.status_code, 200, r1.text)
                    self.assertEqual(
                        [d["initial_credential_id"] for d in r1.json()["devices"]],
                        ["sensor_01", "sensor_02", "sensor_03"],
                    )
                    scanned1 = {d["device_id"] for d in r1.json()["probe"]["scanned_devices"]}
                    self.assertEqual(scanned1, {"sensor_01", "sensor_02", "sensor_03"})

                    # 2. Duplicate custom Device ID must be rejected cleanly with 409
                    r_dup = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "spawn_custom", "device_id": "sensor_01", "count": 1, "provisioned": True},
                        timeout=5,
                    )
                    self.assertEqual(r_dup.status_code, 409)

                    # 3. Auto-generate 2 additional distinct Device IDs when device_id left blank
                    r2 = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "spawn_custom", "count": 2, "provisioned": True},
                        timeout=6,
                    )
                    self.assertEqual(r2.status_code, 200, r2.text)
                    auto_ids = {d["initial_credential_id"] for d in r2.json()["devices"]}
                    self.assertEqual(len(auto_ids), 2)
                    self.assertTrue(auto_ids.isdisjoint(scanned1))

                    # 4. Spawn 2 blank virtual ESP32s with custom slot IDs and enroll one with custom device_id
                    r_blk = sess.post(
                        f"{idp_cfg.issuer}/api/virtual-devices",
                        json={"action": "spawn_custom", "device_id": "labslot", "count": 2, "provisioned": False},
                        timeout=6,
                    )
                    self.assertEqual(r_blk.status_code, 200, r_blk.text)
                    blk_devs = r_blk.json()["devices"]
                    self.assertEqual([d["virtual_device_id"] for d in blk_devs], ["labslot_01", "labslot_02"])
                    enr = sess.post(
                        f"{idp_cfg.issuer}/api/devices/enroll-port",
                        json={
                            "port": blk_devs[0]["port"],
                            "display_name": "Custom Owner",
                            "device_label": "Custom Bench",
                            "device_id": "my_custom_esp_99",
                        },
                        timeout=6,
                    )
                    self.assertEqual(enr.status_code, 201, enr.text)
                    self.assertEqual(enr.json()["credential"]["credential_id"], "my_custom_esp_99")

                    probe_all = sess.post(f"{idp_cfg.issuer}/api/devices/probe", json={}, timeout=6).json()
                    all_ids = {d["device_id"] for d in probe_all["scanned_devices"]}
                    self.assertEqual(len(probe_all["scanned_devices"]), 7)
                    self.assertIn("my_custom_esp_99", all_ids)
                    self.assertIn("labslot_02", all_ids)
            finally:
                vm.clear_all()
                agent.stop()
                idp.stop()

    def test_admin_registrations_portal_immutable_names_and_key_rotation(self):
        from demo_rp import DemoWebsiteRuntime
        from virtual_manager import VirtualESP32Manager

        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        self.assertTrue(sim_bin.exists())

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            certs = generate_local_pki(td_path / "certs")
            ca_file = str(certs["ca_cert"])

            idp_cfg = IDPConfig(
                http_port=0,
                wss_port=0,
                use_tls=True,
                db_path=str(td_path / "idp.sqlite3"),
                keys_dir=str(td_path / "idp_keys"),
                certs_dir=str(td_path / "certs"),
                enable_demo_agent_discovery=True,
                device_mode="virtual",
            )
            idp = IDPServerRuntime(
                idp_cfg,
                shutdown_callback=lambda: True,
                restart_enabled=True,
            )
            idp.start()

            demo = DemoWebsiteRuntime(
                port=0,
                use_tls=True,
                idp_issuer=idp_cfg.issuer,
                client_id="demo-portal-client",
                ca_file=ca_file,
                certs_dir=str(td_path / "certs"),
                shutdown_callback=lambda: True,
                restart_enabled=True,
            )
            demo.start()
            idp.config.demo_url = demo.base_url
            idp.db.upsert_oidc_client(
                client_id="demo-portal-client",
                client_name="Demo Sign-in Portal",
                redirect_uris=[demo.redirect_uri],
            )

            agent = None
            vm = None
            try:
                agent_cfg = LAConfig(
                    idp_http_url=idp_cfg.issuer,
                    idp_wss_url=idp_cfg.wss_url,
                    keystore_path=str(td_path / "la.json"),
                    ca_file=ca_file,
                    use_tls=True,
                    explicit_serial_ports=[],
                    serial_timeout=1.5,
                )
                ks = KeyStore(agent_cfg.keystore_path)
                lae_kid, lae_pk_raw = ks.ensure_lae_keypair()

                sess = requests.Session()
                sess.verify = ca_file
                lae_reg = sess.post(
                    f"{idp_cfg.issuer}/api/lae/register",
                    json={"lae_key_id": lae_kid, "lae_public_key": b64url_encode(lae_pk_raw), "label": "Key-Vault Host"},
                    timeout=5,
                )
                self.assertEqual(lae_reg.status_code, 201)

                vm = VirtualESP32Manager(root_dir=ROOT, data_dir=td_path, idp=idp, ks=ks, lae_kid=lae_kid)
                idp.set_virtual_manager(vm)

                active_kid = idp.keys.active_challenge_kid
                kjson = sess.get(f"{idp_cfg.issuer}/api/keys/idp-challenge", timeout=5).json()
                ks.pin_idp_public_key(
                    active_kid,
                    public_key_from_pem(kjson["keys"][active_kid]["public_key_pem"].encode("ascii")),
                )

                agent = LocalAuthenticatorAgent(agent_cfg, ks, virtual_ports_provider=vm.list_ports)
                agent.start_background()
                self.assertTrue(agent.wait_connected(timeout=5.0))

                # 1. Verify simpler page titles, separate Scan button, Registrations portal, and Demo Sign-in Portal
                admin_html = sess.get(f"{idp_cfg.issuer}/", timeout=5).text
                self.assertIn("Full Control Panel", admin_html)
                self.assertIn("Scan ESP32 Hardware", admin_html)
                self.assertIn("Available ESP32 Devices", admin_html)
                self.assertIn("Signing Key Vault", admin_html)
                self.assertIn("Exit Portal", admin_html)

                reg_list_html = sess.get(f"{idp_cfg.issuer}/registrations", timeout=5).text
                self.assertIn("Registered ESP32 Directory", reg_list_html)
                self.assertIn("Identity Lock Active", reg_list_html)
                self.assertIn("Owner (Locked)", reg_list_html)

                demo_html = sess.get(f"{demo.base_url}/", timeout=5).text
                self.assertIn("Demo Sign-in Portal", demo_html)
                self.assertIn("Full Control Panel", demo_html)
                self.assertIn("Exit Portal", demo_html)

                # 2. Spawn & register blank virtual ESP32 as "Alice"
                sp = sess.post(
                    f"{idp_cfg.issuer}/api/virtual-devices",
                    json={"action": "spawn_custom", "device_id": "esp_alice_lock1", "count": 1, "provisioned": False},
                    timeout=6,
                )
                self.assertEqual(sp.status_code, 200)
                port = sp.json()["devices"][0]["port"]

                enr = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": port, "display_name": "Alice", "device_label": "alice-unit", "device_id": "esp_alice_lock1"},
                    timeout=10,
                )
                self.assertEqual(enr.status_code, 201, enr.text)

                # Verify enriched /api/credentials reports locked_identity & fingerprint
                creds = sess.get(f"{idp_cfg.issuer}/api/credentials", timeout=5).json()["credentials"]
                self.assertEqual(len(creds), 1)
                self.assertTrue(creds[0]["locked_identity"])
                self.assertEqual(creds[0]["owner_name"], "Alice")
                self.assertTrue(creds[0]["puf_fingerprint"])

                # 3. Verify registered ESP32 CANNOT be renamed via /api/cache or /api/devices/enroll-port
                cache_rename = sess.post(
                    f"{idp_cfg.issuer}/api/cache",
                    json={"owner_name": "Mallory", "device_number": "hijacked", "credential_id": "esp_alice_lock1"},
                    timeout=5,
                )
                self.assertEqual(cache_rename.status_code, 409)
                self.assertEqual(cache_rename.json()["error"], "registered_device_locked")

                port_rename = sess.post(
                    f"{idp_cfg.issuer}/api/devices/enroll-port",
                    json={"port": port, "display_name": "Mallory"},
                    timeout=8,
                )
                self.assertEqual(port_rename.status_code, 409)
                self.assertEqual(port_rename.json()["error"], "registered_device_locked")

                # Verify name remained "Alice"
                creds_still = sess.get(f"{idp_cfg.issuer}/api/credentials", timeout=5).json()["credentials"]
                self.assertEqual(creds_still[0]["display_name"], "Alice")

                # 4. Rotate BOTH IDP Challenge & OIDC Signing Keys + Auto-Sync to connected LA & Virtual ESP32
                rot = sess.post(
                    f"{idp_cfg.issuer}/api/keys/rotate-challenge",
                    json={"purpose": "both", "sync_connected": True},
                    timeout=8,
                )
                self.assertEqual(rot.status_code, 200, rot.text)
                rj = rot.json()
                self.assertEqual(rj["active_kid"], "idp-sig-v2")
                self.assertEqual(rj["active_oidc_kid"], "idp-oidc-v2")
                self.assertEqual(rj["sync"]["pinned_agents"], 1)
                synced_cids = [s["credential_id"] for s in rj["sync"]["synced_ports"]]
                self.assertIn("esp_alice_lock1", synced_cids)

                # 5. Full OIDC Sign-In using the NEW rotated challenge & OIDC keys succeeds end-to-end!
                r_login = sess.get(f"{demo.base_url}/login", allow_redirects=True, timeout=5)
                dsid = parse_qs(urlparse(r_login.url).query)["discovery_session_id"][0]
                sess.post(f"{idp_cfg.issuer}/api/discovery/{dsid}/demo-discover", timeout=5)
                deadline = time.time() + 6.0
                choices = []
                while time.time() < deadline:
                    st = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    if st.get("choices"):
                        choices = st["choices"]
                        break
                    time.sleep(0.1)
                alice_choices = [c for c in choices if c.get("port") == port]
                self.assertEqual(len(alice_choices), 1)
                sess.post(
                    f"{idp_cfg.issuer}/api/discovery/{dsid}/select",
                    json={"choice_id": alice_choices[0]["choice_id"]},
                    timeout=5,
                )
                deadline = time.time() + 8.0
                redir = None
                last_st2 = None
                while time.time() < deadline:
                    st2 = sess.get(f"{idp_cfg.issuer}/api/discovery/{dsid}/status", timeout=5).json()
                    last_st2 = st2
                    if st2.get("status") in ("completed", "authenticated") and st2.get("redirect_url"):
                        redir = st2["redirect_url"]
                        break
                    if st2.get("status") in ("failed", "rejected", "error", "expired"):
                        break
                    time.sleep(0.1)
                self.assertIsNotNone(redir, f"Auth did not authenticate: {last_st2}")
                cb = sess.get(redir, allow_redirects=True, timeout=5)
                self.assertIn("Alice", cb.text)

                # 5b. Verify Systematic Architecture of Logs page & complete sign-in trace capture
                logs_html = sess.get(f"{idp_cfg.issuer}/logs", timeout=5)
                self.assertEqual(logs_html.status_code, 200)
                self.assertIn("Systematic Architecture of Logs", logs_html.text)
                self.assertIn("/static/logs.js", logs_html.text)
                # Separate page for logs only (no device provisioning form fields mixed in)
                self.assertNotIn("btn-reg-submit", logs_html.text)

                logs_api = sess.get(f"{idp_cfg.issuer}/api/logs?kind=signin", timeout=5)
                self.assertEqual(logs_api.status_code, 200)
                lj = logs_api.json()
                signin_trace = next((t for t in lj["traces"] if t["trace_id"] == dsid), None)
                self.assertIsNotNone(signin_trace, f"Missing sign-in trace {dsid}")
                self.assertEqual(signin_trace["status"], "completed")
                msg_types = [s["message_type"] for s in signin_trace["steps"]]
                for expected_mtype in (
                    "OIDC_AUTH_REQUEST",
                    "DISCOVERY_PROOF",
                    "AUTH_CHOICE_SELECTED",
                    "CHALLENGE_BUILT_AND_HPKE_SEALED",
                    "HPKE_UNSEAL_AND_COSIGN",
                    "UART_FRAME_TX:AUTH_REQUEST",
                    "UART_FRAME_RX:AUTH_RESPONSE",
                    "AUTH_RESPONSE_RECEIVED",
                    "AUTH_VERIFY_AND_CODE_MINTED",
                    "OIDC_TOKEN_EXCHANGE",
                ):
                    self.assertIn(expected_mtype, msg_types, f"Missing step {expected_mtype}: {msg_types}")
                chal_step = next(s for s in signin_trace["steps"] if s["message_type"] == "CHALLENGE_BUILT_AND_HPKE_SEALED")
                self.assertEqual(chal_step["payload"]["idp_signing_kid"], "idp-sig-v2")
                self.assertTrue(chal_step["payload"]["idp_signature_b64"])
                hw_rx = next(s for s in signin_trace["steps"] if s["message_type"] == "UART_FRAME_RX:AUTH_RESPONSE")
                self.assertEqual(hw_rx["payload"]["result_code"], "OK")
                self.assertGreaterEqual(hw_rx["payload"]["monotonic_counter"], 1)
                tok_step = next(s for s in signin_trace["steps"] if s["message_type"] == "OIDC_TOKEN_EXCHANGE")
                self.assertTrue(tok_step["payload"]["pkce_verified"])
                self.assertEqual(tok_step["payload"]["id_token_claims"]["amr"], ["hwk", "puf"])

                clr = sess.post(f"{idp_cfg.issuer}/api/logs/clear", json={}, timeout=5)
                self.assertEqual(clr.status_code, 200)
                self.assertEqual(sess.get(f"{idp_cfg.issuer}/api/logs", timeout=5).json()["events"], [])

                # 6. Auto-rotation schedule + overlap key revocation
                auto_on = sess.post(
                    f"{idp_cfg.issuer}/api/keys/auto-rotate",
                    json={"interval_seconds": 30, "include_oidc": True, "sync_connected": True},
                    timeout=5,
                )
                self.assertEqual(auto_on.status_code, 200)
                self.assertTrue(auto_on.json()["auto_rotate"]["enabled"])
                self.assertEqual(auto_on.json()["auto_rotate"]["interval_seconds"], 30)

                rev_active = sess.post(
                    f"{idp_cfg.issuer}/api/keys/revoke",
                    json={"kid": "idp-sig-v2", "purpose": "challenge_sig"},
                    timeout=5,
                )
                self.assertEqual(rev_active.status_code, 400)

                rev_old = sess.post(
                    f"{idp_cfg.issuer}/api/keys/revoke",
                    json={"kid": "idp-sig-v1", "purpose": "challenge_sig"},
                    timeout=5,
                )
                self.assertEqual(rev_old.status_code, 200)
                chal_statuses = {k["kid"]: k["status"] for k in rev_old.json()["challenge_keys"]}
                self.assertEqual(chal_statuses["idp-sig-v1"], "revoked")
                self.assertEqual(chal_statuses["idp-sig-v2"], "active")

                auto_off = sess.post(
                    f"{idp_cfg.issuer}/api/keys/auto-rotate",
                    json={"interval_seconds": 0},
                    timeout=5,
                )
                self.assertFalse(auto_off.json()["auto_rotate"]["enabled"])
            finally:
                if agent:
                    agent.stop()
                if vm:
                    vm.clear_all()
                demo.stop()
                idp.stop()


if __name__ == "__main__":
    unittest.main()
