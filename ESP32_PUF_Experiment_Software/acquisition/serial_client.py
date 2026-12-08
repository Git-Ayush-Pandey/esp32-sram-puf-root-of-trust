from __future__ import annotations

import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parent.parent

if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

import serial

from protocol.framing import (
    Frame,
    HEADER,
    MAGIC,
    MSG_INFO,
    MSG_PING,
    MSG_READ_ALL,
    MSG_READY,
    MSG_RESET,
    MSG_SLEEP,
    REGION_A,
    REGION_C,
    REGION_ALL,
    decode_frame,
    encode_frame,
)


# ---------------------------------------------------------------------------
# READ_ALL retry configuration
# ---------------------------------------------------------------------------

# Maximum number of complete READ_ALL transactions attempted for one
# measurement.
#
# IMPORTANT:
# The same measurement_id is reused across all attempts.
MAX_READ_ALL_ATTEMPTS = 3

# After a failed READ_ALL transaction, wait until the old response has
# stopped arriving before issuing a new READ_ALL request.
READ_ALL_DRAIN_IDLE_SECONDS = 0.15

# Safety limit so a permanently noisy/stuck serial stream cannot make the
# retry cleanup wait forever.
READ_ALL_DRAIN_MAX_SECONDS = 12.0

# Wait after a failed READ_ALL transaction before issuing the next request.
#
# This gives the UART/USB path and ESP32 time to settle.
READ_ALL_RETRY_DELAY_SECONDS = 30.0


@dataclass
class DeviceInfo:
    mac: str
    chip_revision: int
    cpu_mhz: int
    boot_counter: int
    sleep_counter: int
    reset_reason: int
    wakeup_cause: int
    firmware_version: str
    puf_a_start: int = 0
    puf_a_size: int = 0
    puf_c_start: int = 0
    puf_c_size: int = 0


class PUFSerialClient:

    def __init__(
        self,
        port: str,
        baud: int = 115200,
        timeout: float = 1.0,
    ):
        self.ser = serial.Serial()
        self.ser.port = port
        self.ser.baudrate = baud
        self.ser.timeout = timeout

        # Do not allow automatic DTR/RTS reset behavior.
        self.ser.dtr = False
        self.ser.rts = False

        self.ser.open()

        # Host-side frame receive buffer.
        self._rx = bytearray()

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass

    def _write(self, frame: Frame):
        self.ser.write(encode_frame(frame))
        self.ser.flush()

    # -----------------------------------------------------------------------
    # Serial receive helpers
    # -----------------------------------------------------------------------

    def _read_frame(self, deadline: float) -> Frame:

        magic_bytes = MAGIC.to_bytes(4, "little")

        while True:

            idx = self._rx.find(magic_bytes)

            if idx >= 0:

                # Remove garbage before the frame magic.
                if idx > 0:
                    del self._rx[:idx]

                if len(self._rx) >= HEADER.size:

                    payload_len = int.from_bytes(
                        self._rx[HEADER.size - 2:HEADER.size],
                        "little",
                    )

                    frame_len = (
                        HEADER.size
                        + payload_len
                        + 4
                    )

                    if len(self._rx) >= frame_len:

                        raw = bytes(
                            self._rx[:frame_len]
                        )

                        del self._rx[:frame_len]

                        # decode_frame() performs strict CRC validation.
                        return decode_frame(raw)

            if time.monotonic() >= deadline:
                break

            to_read = max(
                1,
                min(
                    4096,
                    getattr(
                        self.ser,
                        "in_waiting",
                        0,
                    )
                    or 4096,
                ),
            )

            chunk = self.ser.read(to_read)

            if chunk:
                self._rx.extend(chunk)
            else:
                time.sleep(0.005)

        raise TimeoutError(
            "timed out waiting for a valid frame"
        )

    def _clear_receive_state(self):
        """
        Clear both layers of the host receive state.

        _rx contains bytes already pulled from pyserial.

        reset_input_buffer() clears bytes still waiting inside the OS/
        pyserial serial input buffer.
        """

        self._rx.clear()

        try:
            self.ser.reset_input_buffer()
        except Exception:
            pass

    def _drain_stale_serial_data(self):
        """
        After a failed READ_ALL transaction, discard bytes belonging to the
        previous response before starting a fresh READ_ALL transaction.

        This is particularly important after a CRC failure because the ESP32
        may already have transmitted additional frames from the old request.
        """

        self._rx.clear()

        start = time.monotonic()
        last_data = start

        while True:

            now = time.monotonic()

            if (
                now - last_data
                >= READ_ALL_DRAIN_IDLE_SECONDS
            ):
                break

            if (
                now - start
                >= READ_ALL_DRAIN_MAX_SECONDS
            ):
                break

            waiting = getattr(
                self.ser,
                "in_waiting",
                0,
            )

            if waiting:
                chunk = self.ser.read(
                    min(waiting, 4096)
                )

                if chunk:
                    last_data = time.monotonic()

                continue

            time.sleep(0.01)

        # Make absolutely sure no bytes that were already queued by the
        # operating system are carried into the new transaction.
        try:
            self.ser.reset_input_buffer()
        except Exception:
            pass

        self._rx.clear()

    # -----------------------------------------------------------------------
    # Device handshake
    # -----------------------------------------------------------------------

    def wait_for_ready(
        self,
        timeout: float = 8.0,
    ) -> None:

        deadline = (
            time.monotonic()
            + timeout
        )

        time.sleep(0.1)

        self.ping()

        while time.monotonic() < deadline:

            try:

                frame = self._read_frame(
                    deadline
                )

                if frame.msg_type == MSG_READY:
                    return

            except TimeoutError:
                break

        raise TimeoutError(
            "READY frame not received"
        )

    def ping(self):

        self._write(
            Frame(
                MSG_PING,
                REGION_ALL,
                0,
                0,
                1,
                b"",
            )
        )

    # -----------------------------------------------------------------------
    # Device information
    # -----------------------------------------------------------------------

    def info(self) -> DeviceInfo:

        self._write(
            Frame(
                MSG_INFO,
                REGION_ALL,
                0,
                0,
                1,
                b"",
            )
        )

        deadline = (
            time.monotonic()
            + 5
        )

        while True:

            frame = self._read_frame(
                deadline
            )

            if frame.msg_type != MSG_INFO:
                continue

            payload = frame.payload

            if len(payload) < 20:
                raise ValueError(
                    "INFO payload too short"
                )

            mac = ":".join(
                f"{byte:02X}"
                for byte in payload[:6]
            )

            revision = payload[6]

            cpu_mhz = int.from_bytes(
                payload[7:9],
                "little",
            )

            boot_counter = int.from_bytes(
                payload[9:13],
                "little",
            )

            sleep_counter = int.from_bytes(
                payload[13:17],
                "little",
            )

            reset_reason = payload[17]

            wakeup_cause = payload[18]

            firmware_length = payload[19]

            if (
                20 + firmware_length
                > len(payload)
            ):
                raise ValueError(
                    "invalid INFO firmware string length"
                )

            firmware_version = payload[
                20:20 + firmware_length
            ].decode(
                "utf-8",
                "replace",
            )

            if (
                len(payload)
                >= 20 + firmware_length + 16
            ):
                (
                    puf_a_start,
                    puf_a_size,
                    puf_c_start,
                    puf_c_size,
                ) = struct.unpack_from(
                    "<IIII",
                    payload,
                    20 + firmware_length,
                )
            else:
                puf_a_start = 0
                puf_a_size = 0
                puf_c_start = 0
                puf_c_size = 0

            return DeviceInfo(
                mac=mac,
                chip_revision=revision,
                cpu_mhz=cpu_mhz,
                boot_counter=boot_counter,
                sleep_counter=sleep_counter,
                reset_reason=reset_reason,
                wakeup_cause=wakeup_cause,
                firmware_version=firmware_version,
                puf_a_start=puf_a_start,
                puf_a_size=puf_a_size,
                puf_c_start=puf_c_start,
                puf_c_size=puf_c_size,
            )

    # -----------------------------------------------------------------------
    # READ_ALL implementation
    # -----------------------------------------------------------------------

    def _read_all_once(
        self,
        measurement_id: int,
        timeout: float,
    ) -> dict[str, bytes]:
        """
        Execute exactly one complete READ_ALL transaction.

        No retry logic belongs here. If anything goes wrong, the exception
        is propagated to read_all(), which decides whether the transaction
        should be retried.
        """

        from common.config import (
            PUF_A_SIZE,
            PUF_C_SIZE,
            TOTAL_PUF_SIZE,
        )

        expected_sizes = {
            REGION_A: PUF_A_SIZE,
            REGION_C: PUF_C_SIZE,
        }

        chunks = {
            REGION_A: {},
            REGION_C: {},
        }

        totals = {}

        # Send a completely fresh READ_ALL request.
        self._write(
            Frame(
                MSG_READ_ALL,
                REGION_ALL,
                measurement_id,
                0,
                1,
                b"",
            )
        )

        deadline = (
            time.monotonic()
            + timeout
        )

        while time.monotonic() < deadline:

            frame = self._read_frame(
                deadline
            )

            if frame.msg_type != MSG_READ_ALL:
                continue

            if frame.measurement_id != measurement_id:
                raise ValueError(
                    "measurement ID mismatch"
                )

            if frame.region not in expected_sizes:
                raise ValueError(
                    f"unexpected region "
                    f"0x{frame.region:02X}"
                )

            if frame.total_chunks == 0:
                raise ValueError(
                    "invalid total_chunks=0"
                )

            if (
                frame.sequence
                >= frame.total_chunks
            ):
                raise ValueError(
                    "invalid chunk sequence"
                )

            region_chunks = chunks[
                frame.region
            ]

            if frame.sequence in region_chunks:
                raise ValueError(
                    f"duplicate chunk: "
                    f"region=0x{frame.region:02X}, "
                    f"sequence={frame.sequence}"
                )

            region_chunks[
                frame.sequence
            ] = frame.payload

            previous_total = totals.get(
                frame.region
            )

            if (
                previous_total is not None
                and previous_total
                != frame.total_chunks
            ):
                raise ValueError(
                    "total_chunks changed "
                    "within a region"
                )

            totals[
                frame.region
            ] = frame.total_chunks

            complete = True

            for (
                region_id,
                expected_size,
            ) in expected_sizes.items():

                if (
                    totals.get(region_id)
                    is None
                ):
                    complete = False
                    break

                if (
                    len(chunks[region_id])
                    != totals[region_id]
                ):
                    complete = False
                    break

                received_size = sum(
                    len(data)
                    for data in chunks[
                        region_id
                    ].values()
                )

                if (
                    received_size
                    != expected_size
                ):
                    complete = False
                    break

            if complete:
                break

        else:
            raise TimeoutError(
                "timed out receiving complete "
                f"{TOTAL_PUF_SIZE // 1024} KiB "
                "PUF reading"
            )

        result = {}

        for (
            name,
            region_id,
        ) in (
            ("A", REGION_A),
            ("C", REGION_C),
        ):

            total_chunks = totals[
                region_id
            ]

            data = b"".join(
                chunks[region_id][sequence]
                for sequence in range(
                    total_chunks
                )
            )

            expected = expected_sizes[
                region_id
            ]

            if len(data) != expected:
                raise ValueError(
                    f"{name}: received "
                    f"{len(data)} bytes, "
                    f"expected {expected}"
                )

            result[name] = data

        total_received = (
            len(result["A"])
            + len(result["C"])
        )

        if total_received != TOTAL_PUF_SIZE:
            raise ValueError(
                f"total PUF payload mismatch: "
                f"{total_received} bytes, "
                f"expected {TOTAL_PUF_SIZE}"
            )

        return result

    def read_all(
        self,
        measurement_id: int,
        timeout: float = 90.0,
    ) -> dict[str, bytes]:
        """
        Read the complete 96 KiB PUF image.

        CRC mismatch and READ_ALL timeout are treated as transient transport
        failures.

        The complete READ_ALL transaction is retried up to
        MAX_READ_ALL_ATTEMPTS times.

        IMPORTANT:
        - The same measurement_id is reused for every retry.
        - No partial transaction is returned.
        - No corrupted data can reach save_reading().
        - Other protocol ValueErrors remain fatal.
        """

        last_error = None

        for attempt in range(
            1,
            MAX_READ_ALL_ATTEMPTS + 1,
        ):

            print(
                f"\n    READ_ALL attempt "
                f"{attempt}/{MAX_READ_ALL_ATTEMPTS}..."
            )

            try:

                result = self._read_all_once(
                    measurement_id,
                    timeout,
                )

                if attempt > 1:
                    print(
                        "    READ_ALL recovery "
                        "successful."
                    )

                return result

            except ValueError as error:

                error_text = str(error)

                # CRC mismatch is the only ValueError treated as a
                # recoverable transport error.
                if "CRC mismatch" not in error_text:
                    raise

                last_error = error

                print(
                    f"    [CRC ERROR] CRC mismatch "
                    f"on READ_ALL attempt "
                    f"{attempt}/"
                    f"{MAX_READ_ALL_ATTEMPTS}."
                )

                if (
                    attempt
                    >= MAX_READ_ALL_ATTEMPTS
                ):
                    break

                print(
                    "    Discarding corrupted "
                    "transaction..."
                )

                self._drain_stale_serial_data()

                print(
                    f"    Waiting "
                    f"{READ_ALL_RETRY_DELAY_SECONDS:.0f} "
                    "seconds before retry..."
                )

                time.sleep(
                    READ_ALL_RETRY_DELAY_SECONDS
                )

            except TimeoutError as error:

                # A timeout can happen if a frame is lost entirely rather
                # than corrupted. For this acquisition system it is safer
                # to retry the complete transaction than to save anything
                # partial.
                last_error = error

                print(
                    f"\n    [TIMEOUT] READ_ALL timeout "
                    f"on attempt {attempt}/"
                    f"{MAX_READ_ALL_ATTEMPTS}."
                )

                if (
                    attempt
                    >= MAX_READ_ALL_ATTEMPTS
                ):
                    break

                print(
                    "    Discarding incomplete "
                    "transaction..."
                )

                self._drain_stale_serial_data()

                print(
                    f"    Waiting "
                    f"{READ_ALL_RETRY_DELAY_SECONDS:.0f} "
                    "seconds before retry..."
                )

                time.sleep(
                    READ_ALL_RETRY_DELAY_SECONDS
                )

        if last_error is not None:
            raise RuntimeError(
                "READ_ALL failed after "
                f"{MAX_READ_ALL_ATTEMPTS} attempts: "
                f"{last_error}"
            ) from last_error

        raise RuntimeError(
            "READ_ALL failed without a "
            "reported error"
        )

    # -----------------------------------------------------------------------
    # Deep sleep / reset commands
    # -----------------------------------------------------------------------

    def request_deep_sleep(
        self,
        seconds: float,
    ):

        if seconds <= 0:
            raise ValueError(
                "sleep duration must be > 0"
            )

        milliseconds = min(
            0xFFFFFFFF,
            max(
                1,
                int(seconds * 1000),
            ),
        )

        self._write(
            Frame(
                MSG_SLEEP,
                REGION_ALL,
                0,
                0,
                1,
                milliseconds.to_bytes(
                    4,
                    "little",
                ),
            )
        )

    def request_reset(self):

        self._write(
            Frame(
                MSG_RESET,
                REGION_ALL,
                0,
                0,
                1,
                b"",
            )
        )