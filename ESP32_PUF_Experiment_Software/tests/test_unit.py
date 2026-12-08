from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from common.config import (
    MEMORY_MAP_REVISION,
    NUM_READINGS,
    MIN_WAIT_SECONDS,
    PUF_A_START,
    PUF_A_SIZE,
    PUF_A_END,
    PUF_C_START,
    PUF_C_SIZE,
    PUF_C_END,
    TOTAL_PUF_SIZE,
    EXPERIMENT_CONDITIONS,
)
from protocol.framing import (
    Frame,
    MAGIC,
    REGION_A,
    REGION_C,
    REGION_ALL,
    MSG_PING,
    MSG_READY,
    MSG_INFO,
    MSG_READ_ALL,
    crc32_ieee,
    encode_frame,
    decode_frame,
)
from protocol.device_registry import DeviceRegistry


class TestMemoryConfig(unittest.TestCase):
    def test_memory_boundaries(self):
        # Revision guard — fails immediately if config.py is not on v2.3
        self.assertEqual(MEMORY_MAP_REVISION, "v2.3")

        # PUF-A: 80 KiB DRAM
        self.assertEqual(PUF_A_START, 0x3FFC71F8)
        self.assertEqual(PUF_A_SIZE, 80 * 1024)
        self.assertEqual(PUF_A_END, 0x3FFDB1F8)

        # PUF-C: 16 KiB DRAM
        self.assertEqual(PUF_C_START, 0x3FFB9A20)
        self.assertEqual(PUF_C_SIZE, 16 * 1024)
        self.assertEqual(PUF_C_END, 0x3FFBDA20)

        # Total must be exactly 96 KiB (98,304 bytes / 786,432 bits)
        self.assertEqual(TOTAL_PUF_SIZE, 96 * 1024)
        self.assertEqual(TOTAL_PUF_SIZE, 98304)

        self.assertEqual(EXPERIMENT_CONDITIONS, ("software_reset", "deep_sleep"))


class TestProtocolFraming(unittest.TestCase):
    def test_crc32(self):
        data = b"123456789"
        self.assertEqual(crc32_ieee(data), 0xCBF43926)

    def test_frame_encode_decode(self):
        f = Frame(
            msg_type=MSG_READ_ALL,
            region=REGION_ALL,
            measurement_id=0x12345678,
            sequence=1,
            total_chunks=96,
            payload=b"A" * 1024,
        )
        wire_bytes = encode_frame(f)
        self.assertEqual(len(wire_bytes), 22 + 1024 + 4)

        decoded = decode_frame(wire_bytes)
        self.assertEqual(decoded.msg_type, MSG_READ_ALL)
        self.assertEqual(decoded.region, REGION_ALL)
        self.assertEqual(decoded.measurement_id, 0x12345678)
        self.assertEqual(decoded.sequence, 1)
        self.assertEqual(decoded.total_chunks, 96)
        self.assertEqual(decoded.payload, b"A" * 1024)


class TestDeviceRegistry(unittest.TestCase):
    def test_registry_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            reg_path = Path(tmpdir) / "registry.json"
            reg = DeviceRegistry(reg_path, max_devices=10)

            # First device
            d1, is_new1 = reg.identify("EC:A5:E1:C0:E8:FC")
            self.assertEqual(d1, "device_01")
            self.assertTrue(is_new1)

            # Reconnection of first device
            d1_again, is_new1_again = reg.identify("EC:A5:E1:C0:E8:FC")
            self.assertEqual(d1_again, "device_01")
            self.assertFalse(is_new1_again)

            # Second device
            d2, is_new2 = reg.identify("AA:BB:CC:DD:EE:FF")
            self.assertEqual(d2, "device_02")
            self.assertTrue(is_new2)

            # Collision prevention
            with self.assertRaises(ValueError):
                reg.identify("AA:BB:CC:DD:EE:FF", requested_device="device_01")


if __name__ == "__main__":
    unittest.main()

