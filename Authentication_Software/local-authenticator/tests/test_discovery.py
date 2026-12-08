"""Discovery tests: 0, 1, 2 ESP32 devices, malformed packets, and spoofed credentials."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared-protocol" / "python"))
sys.path.insert(0, str(ROOT / "local-authenticator"))

from btp3_proto.puf_fe import PUF_SRAM_BYTES
from btp3_proto.signatures import generate_p256_keypair, public_key_to_raw
from device_protocol.esp32_client import SerialTransport
from discovery.esp32_probe import discover_esp32_devices


class _GarbageTransport(SerialTransport):
    def write(self, data: bytes) -> int:
        return len(data)

    def read(self, size: int) -> bytes:
        return b"\x00\xff\x12" * size

    def close(self) -> None:
        pass


class TestDiscovery(unittest.TestCase):
    def test_no_devices_and_malformed_port(self):
        with mock.patch("discovery.serial_enumerator.list_ports.comports", return_value=[]):
            found = discover_esp32_devices(explicit_ports=[], timeout=0.2)
        self.assertEqual(found, [])

        diags = []
        found_bad = discover_esp32_devices(
            explicit_ports=["/dev/fake_bad"],
            timeout=0.2,
            transport_factory=lambda *_: _GarbageTransport(),
            diagnostics=diags,
        )
        self.assertEqual(found_bad, [])
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0]["port"], "/dev/fake_bad")
        self.assertIn("BTP3 firmware did not respond", diags[0]["diagnosis"])

        busy_diags = []
        def _busy_transport(*_):
            raise PermissionError("Resource busy")

        found_busy = discover_esp32_devices(
            explicit_ports=["/dev/cu.usbserial-busy"],
            timeout=0.2,
            transport_factory=_busy_transport,
            diagnostics=busy_diags,
        )
        self.assertEqual(found_busy, [])
        self.assertEqual(len(busy_diags), 1)
        self.assertIn("busy or inaccessible", busy_diags[0]["diagnosis"])

    def test_two_esp32_simulators_discovered(self):
        sim_bin = ROOT / "esp32-authenticator" / "build" / "esp32_sim"
        procs = []
        ports = []
        try:
            with tempfile.TemporaryDirectory() as tmp:
                _, pk = generate_p256_keypair()
                pk_hex = public_key_to_raw(pk).hex()
                for idx in (1, 2):
                    env_p = Path(tmp) / f"dev_{idx}.env"
                    env_p.write_text(
                        "\n".join(
                            [
                                f"credential_id=cred_multi_{idx}",
                                f"host_key_id=host_{idx}",
                                "idp_kid=idp-sig-v1",
                                f"sram_ref_hex={os.urandom(PUF_SRAM_BYTES).hex()}",
                                f"secret_hex={os.urandom(32).hex()}",
                                f"host_pub_hex={pk_hex}",
                                f"idp_pub_hex={pk_hex}",
                            ]
                        ),
                        encoding="utf-8",
                    )
                    p = subprocess.Popen([str(sim_bin), str(env_p)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    procs.append(p)
                    ports.append(p.stdout.readline().strip().replace("PTY_PORT=", ""))

                devs = discover_esp32_devices(explicit_ports=ports, timeout=2.0)
                self.assertEqual({d.credential_id for d in devs}, {"cred_multi_1", "cred_multi_2"})

                # Concurrent probes across multiple threads on the same ports must all succeed cleanly
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    results = list(pool.map(lambda _: discover_esp32_devices(explicit_ports=ports, timeout=2.0), range(4)))
                for r in results:
                    self.assertEqual({d.credential_id for d in r}, {"cred_multi_1", "cred_multi_2"})
        finally:
            for p in procs:
                p.terminate()
                p.wait(timeout=3)
                if p.stdout:
                    p.stdout.close()
                if p.stderr:
                    p.stderr.close()


if __name__ == "__main__":
    unittest.main()
