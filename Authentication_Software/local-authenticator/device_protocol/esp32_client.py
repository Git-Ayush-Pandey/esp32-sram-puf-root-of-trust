"""USB-to-UART serial client for communicating with an ESP32 authenticator."""

from __future__ import annotations

import hashlib
import os
import select
import struct
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable
import zlib

import serial

from btp3_proto.serial_frame import (
    HEADER_SIZE,
    TRAILER_SIZE,
    FrameError,
    MsgType,
    SerialFrame,
    encode_frame,
    read_frame_from_stream,
)
from btp3_proto.signatures import b64url_encode
from btp3_proto.trace import build_trace_event
from device_protocol import commands


class ESP32DeviceError(Exception):
    """Raised on serial I/O error or ESP32 protocol error response."""


_PORT_LOCKS_GUARD = threading.Lock()
_PORT_LOCKS: dict[str, threading.Lock] = {}


def _get_port_lock(port: str) -> threading.Lock:
    with _PORT_LOCKS_GUARD:
        lock = _PORT_LOCKS.get(port)
        if lock is None:
            lock = threading.Lock()
            _PORT_LOCKS[port] = lock
        return lock


class SerialTransport:
    """Abstract stream transport supporting pyserial or raw POSIX PTY/file descriptors."""

    def write(self, data: bytes) -> int:
        raise NotImplementedError

    def read(self, size: int) -> bytes:
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError


class PySerialTransport(SerialTransport):
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 5.0, boot_wait: float = 0.55):
        ser = serial.Serial()
        ser.port = port
        ser.baudrate = baudrate
        ser.timeout = timeout
        ser.rtscts = False
        ser.dsrdtr = False
        ser.dtr = False
        ser.rts = False
        ser.open()
        # Opening USB-UART on macOS pulses DTR/RTS and resets ESP32; wait for boot and drain ROM banner
        if boot_wait > 0:
            time.sleep(boot_wait)
            ser.reset_input_buffer()
        self._ser = ser

    def write(self, data: bytes) -> int:
        n = self._ser.write(data)
        self._ser.flush()
        return n or 0

    def read(self, size: int) -> bytes:
        return self._ser.read(size)

    def reset_input(self) -> None:
        self._ser.reset_input_buffer()

    def close(self) -> None:
        self._ser.close()


_SERIAL_CACHE: dict[str, PySerialTransport] = {}


def close_cached_serial_port(port: str) -> None:
    tr = _SERIAL_CACHE.pop(port, None)
    if tr is not None:
        try:
            tr.close()
        except Exception:
            pass


def close_stale_serial_ports(active_ports: set[str]) -> None:
    """Close any cached USB serial handles for ports that are no longer attached."""
    stale = [p for p in list(_SERIAL_CACHE.keys()) if p not in active_ports]
    for port in stale:
        close_cached_serial_port(port)


class PosixFdTransport(SerialTransport):
    """Transport over a POSIX PTY slave path (used for compiled C ESP32 simulator)."""

    def __init__(self, path: str, timeout: float = 2.0):
        self._fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
        self._timeout = timeout

    def write(self, data: bytes) -> int:
        return os.write(self._fd, data)

    def read(self, size: int) -> bytes:
        buf = bytearray()
        deadline = time.monotonic() + self._timeout
        while len(buf) < size:
            rem = deadline - time.monotonic()
            if rem <= 0:
                break
            r, _, _ = select.select([self._fd], [], [], rem)
            if not r:
                break
            chunk = os.read(self._fd, size - len(buf))
            if not chunk:
                break
            buf.extend(chunk)
        return bytes(buf)

    def close(self) -> None:
        os.close(self._fd)


def open_serial_transport(port: str, baudrate: int = 115200, timeout: float = 2.0) -> SerialTransport:
    if port.startswith("/dev/ttys") or port.startswith("/dev/pts/"):
        return PosixFdTransport(port, timeout=timeout)
    return PySerialTransport(port, baudrate=baudrate, timeout=timeout)


@dataclass(frozen=True)
class DiscoveredESP32:
    port: str
    credential_id: str
    protocol_version: int
    firmware_version: str
    capabilities: list[str]
    usb_serial: str = ""
    usb_description: str = ""


def _summarize_uart_cbor(msg_type: MsgType, payload: bytes) -> dict[str, Any]:
    """Decode non-secret CBOR command/response metadata for protocol trace inspection."""
    try:
        m = commands.decode_cbor_response(payload)
    except Exception:
        return {"raw_len_bytes": len(payload)}
    if msg_type == MsgType.GET_INFO_REQ:
        return {"command": "GET_INFO_REQ"}
    if msg_type == MsgType.GET_INFO_RESP:
        return {"protocol_version": m.get(1), "firmware_version": m.get(2), "chip_model": m.get(3, "ESP32")}
    if msg_type == MsgType.DISCOVER_REQ:
        return {"command": "DISCOVER_REQ"}
    if msg_type == MsgType.DISCOVER_RESP:
        return {
            "credential_id": m.get(1),
            "protocol_version": m.get(2),
            "firmware_version": m.get(3),
            "capabilities": m.get(4, []),
        }
    if msg_type == MsgType.GET_STATUS_REQ:
        return {"command": "GET_STATUS_REQ"}
    if msg_type == MsgType.GET_STATUS_RESP:
        return {"paired": bool(m.get(1)), "host_key_id": m.get(2, ""), "monotonic_counter": m.get(3, 0)}
    if msg_type == MsgType.PAIR_BEGIN_REQ:
        return {"host_key_id": m.get(1)}
    if msg_type == MsgType.PAIR_BEGIN_RESP:
        return {"status": m.get(1), "host_key_id": m.get(2)}
    if msg_type == MsgType.PAIR_COMMIT_REQ:
        return {
            "host_key_id": m.get(1),
            "host_public_key_len": len(bytes(m.get(2, b""))),
            "idp_public_key_len": len(bytes(m.get(3, b""))),
            "idp_signing_kid": m.get(4),
        }
    if msg_type == MsgType.PAIR_COMMIT_RESP:
        return {"status": m.get(1), "host_key_id": m.get(2)}
    if msg_type == MsgType.REVOKE_PAIRING_REQ:
        return {"host_key_id": m.get(1)}
    if msg_type == MsgType.REVOKE_PAIRING_RESP:
        return {"status": m.get(1)}
    if msg_type == MsgType.ENROLL_REQ:
        return {"credential_id": m.get(1), "enrollment_nonce": m.get(2), "force": bool(m.get(3, False))}
    if msg_type == MsgType.ENROLL_RESP:
        return {
            "credential_id": m.get(1),
            "device_public_key_b64": b64url_encode(bytes(m.get(2, b""))),
            "pop_signature_b64": b64url_encode(bytes(m.get(3, b""))),
            "key_version": m.get(4, 1),
            "sram_ones_pct": m.get(5, 50),
        }
    if msg_type == MsgType.AUTH_REQUEST:
        cbytes = bytes(m.get(4, b""))
        return {
            "protocol_version": m.get(1),
            "credential_id": m.get(2),
            "transaction_id": m.get(3),
            "challenge_len_bytes": len(cbytes),
            "challenge_sha256": hashlib.sha256(cbytes).hexdigest(),
            "idp_signing_kid": m.get(6),
            "idp_signature_b64": b64url_encode(bytes(m.get(5, b""))),
            "host_key_id": m.get(7),
            "host_signature_b64": b64url_encode(bytes(m.get(8, b""))),
        }
    if msg_type == MsgType.AUTH_RESPONSE:
        return {
            "protocol_version": m.get(1),
            "credential_id": m.get(2),
            "transaction_id": m.get(3),
            "device_signature_b64": b64url_encode(bytes(m.get(4, b""))),
            "monotonic_counter": m.get(5),
            "result_code": m.get(6, "OK"),
        }
    if msg_type == MsgType.ERROR_RESP:
        return {"error_code": m.get(1), "message": m.get(2, "unknown")}
    return {"keys": sorted(str(k) for k in m.keys())}


class ESP32Client:
    """Thread-safe request/response client for one ESP32 serial port."""

    def __init__(
        self,
        port: str,
        *,
        baudrate: int = 115200,
        timeout: float = 5.0,
        transport_factory: Callable[[str, int, float], SerialTransport] = open_serial_transport,
        trace_callback: Callable[[dict[str, Any]], None] | None = None,
        trace_context: dict[str, str] | None = None,
    ):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._factory = transport_factory
        self._trace_callback = trace_callback
        self._trace_context = dict(trace_context or {})
        self._lock = threading.Lock()
        self._req_counter = 1

    def _emit_trace(self, ev: dict[str, Any]) -> None:
        if self._trace_callback is None:
            return
        try:
            self._trace_callback(ev)
        except Exception:
            pass

    def _next_req_id(self) -> int:
        rid = self._req_counter
        self._req_counter += 1
        return rid

    def _exchange(self, msg_type: MsgType, payload: bytes) -> SerialFrame:
        port_lock = _get_port_lock(self.port)
        is_virtual = self.port.startswith("/dev/ttys") or self.port.startswith("/dev/pts/")
        transport_label = "Virtual PTY" if is_virtual else "USB-UART"
        with port_lock, self._lock:
            req_id = self._next_req_id()
            frame_bytes = encode_frame(msg_type, req_id, payload)
            tx_summary = _summarize_uart_cbor(msg_type, payload) if self._trace_callback is not None else {}
            tx_cred = str(
                tx_summary.get("credential_id")
                or self._trace_context.get("credential_id")
                or ""
            )
            tx_tid = str(
                tx_summary.get("transaction_id")
                or self._trace_context.get("transaction_id")
                or ""
            )
            stage_name = str(
                self._trace_context.get("stage")
                or (
                    "auth_challenge"
                    if msg_type == MsgType.AUTH_REQUEST
                    else "enrollment"
                    if msg_type in (MsgType.ENROLL_REQ, MsgType.PAIR_BEGIN_REQ, MsgType.PAIR_COMMIT_REQ)
                    else "hardware_scan"
                )
            )
            self._emit_trace(
                build_trace_event(
                    stage=stage_name,
                    layer="uart",
                    source_component="Local Authenticator",
                    target_component="ESP32 Hardware",
                    channel=f"UART 0x4254 ({transport_label})",
                    message_type=f"UART_FRAME_TX:{msg_type.name}",
                    summary=f"Sent {msg_type.name} (req={req_id}, {len(frame_bytes)}B) to {self.port}",
                    trace_id=self._trace_context.get("trace_id", ""),
                    discovery_session_id=self._trace_context.get("discovery_session_id", ""),
                    transaction_id=tx_tid,
                    credential_id=tx_cred,
                    outcome="ok",
                    payload={
                        "port": self.port,
                        "transport": transport_label,
                        "baudrate": self.baudrate,
                        "magic": "0x4254",
                        "version": 1,
                        "msg_type": msg_type.name,
                        "msg_type_hex": f"0x{int(msg_type):02x}",
                        "request_id": req_id,
                        "frame_len_bytes": len(frame_bytes),
                        "payload_len_bytes": len(payload),
                        "crc32_hex": frame_bytes[-4:].hex(),
                        "cbor_fields": tx_summary,
                    },
                )
            )

            t0 = time.monotonic()
            is_usb_serial = self._factory is open_serial_transport and not is_virtual
            try:
                if is_usb_serial:
                    for attempt in range(2):
                        tr = _SERIAL_CACHE.get(self.port)
                        was_cached = tr is not None
                        if tr is None:
                            tr = PySerialTransport(self.port, self.baudrate, self.timeout)
                            _SERIAL_CACHE[self.port] = tr
                        else:
                            tr._ser.timeout = self.timeout
                            tr.reset_input()
                        try:
                            tr.write(frame_bytes)
                            resp = read_frame_from_stream(tr.read)
                            break
                        except (FrameError, serial.SerialException, OSError):
                            close_cached_serial_port(self.port)
                            if not was_cached or attempt == 1:
                                raise
                        except Exception:
                            close_cached_serial_port(self.port)
                            raise
                else:
                    tr = self._factory(self.port, self.baudrate, self.timeout)
                    try:
                        tr.write(frame_bytes)
                        resp = read_frame_from_stream(tr.read)
                    finally:
                        tr.close()
            except Exception as exc:
                dur_ms = round((time.monotonic() - t0) * 1000.0, 3)
                self._emit_trace(
                    build_trace_event(
                        stage=stage_name,
                        layer="uart",
                        source_component="ESP32 Hardware",
                        target_component="Local Authenticator",
                        channel=f"UART 0x4254 ({transport_label})",
                        message_type=f"UART_FRAME_RX:IO_ERROR",
                        summary=f"UART exchange failed for {msg_type.name} on {self.port}: {exc}",
                        trace_id=self._trace_context.get("trace_id", ""),
                        discovery_session_id=self._trace_context.get("discovery_session_id", ""),
                        transaction_id=tx_tid,
                        credential_id=tx_cred,
                        outcome="error",
                        duration_ms=dur_ms,
                        payload={
                            "port": self.port,
                            "transport": transport_label,
                            "request_id": req_id,
                            "error": str(exc),
                        },
                    )
                )
                raise

            dur_ms = round((time.monotonic() - t0) * 1000.0, 3)
            rx_summary = _summarize_uart_cbor(resp.msg_type, resp.payload) if self._trace_callback is not None else {}
            rx_body = struct.pack(">BBIH", resp.version, int(resp.msg_type), resp.request_id & 0xFFFFFFFF, len(resp.payload)) + resp.payload
            rx_crc = f"{(zlib.crc32(rx_body) & 0xFFFFFFFF):08x}"
            rx_len = HEADER_SIZE + len(resp.payload) + TRAILER_SIZE
            rx_cred = str(rx_summary.get("credential_id") or tx_cred or "")
            rx_tid = str(rx_summary.get("transaction_id") or tx_tid or "")
            if resp.msg_type == MsgType.AUTH_RESPONSE:
                ctr = rx_summary.get("monotonic_counter")
                rc = rx_summary.get("result_code", "OK")
                rx_msg_summary = f"ESP32 signed challenge ({rc}, counter={ctr}, {dur_ms:.1f} ms)"
            elif resp.msg_type == MsgType.ERROR_RESP:
                rx_msg_summary = f"ESP32 returned {rx_summary.get('error_code', 'ERROR')}: {rx_summary.get('message', '')}"
            elif resp.msg_type == MsgType.DISCOVER_RESP:
                rx_msg_summary = f"ESP32 DISCOVER_RESP: {rx_summary.get('credential_id')} (fw={rx_summary.get('firmware_version')}, {dur_ms:.1f} ms)"
            else:
                rx_msg_summary = f"Received {resp.msg_type.name} (req={resp.request_id}, {rx_len}B, {dur_ms:.1f} ms)"

            self._emit_trace(
                build_trace_event(
                    stage=stage_name,
                    layer="uart",
                    source_component="ESP32 Hardware",
                    target_component="Local Authenticator",
                    channel=f"UART 0x4254 ({transport_label})",
                    message_type=f"UART_FRAME_RX:{resp.msg_type.name}",
                    summary=rx_msg_summary,
                    trace_id=self._trace_context.get("trace_id", ""),
                    discovery_session_id=self._trace_context.get("discovery_session_id", ""),
                    transaction_id=rx_tid,
                    credential_id=rx_cred,
                    outcome="error" if resp.msg_type == MsgType.ERROR_RESP else "ok",
                    duration_ms=dur_ms,
                    payload={
                        "port": self.port,
                        "transport": transport_label,
                        "magic": "0x4254",
                        "version": resp.version,
                        "msg_type": resp.msg_type.name,
                        "msg_type_hex": f"0x{int(resp.msg_type):02x}",
                        "request_id": resp.request_id,
                        "frame_len_bytes": rx_len,
                        "payload_len_bytes": len(resp.payload),
                        "crc32_hex": rx_crc,
                        **rx_summary,
                    },
                )
            )
        if resp.request_id != req_id:
            raise ESP32DeviceError(f"Mismatched request_id: got {resp.request_id}, expected {req_id}")
        if resp.msg_type == MsgType.ERROR_RESP:
            err = commands.decode_cbor_response(resp.payload)
            raise ESP32DeviceError(f"Device error {err.get(1)}: {err.get(2, 'unknown')}")
        return resp

    def get_info(self) -> dict[str, Any]:
        resp = self._exchange(MsgType.GET_INFO_REQ, commands.encode_get_info_req())
        if resp.msg_type != MsgType.GET_INFO_RESP:
            raise ESP32DeviceError("Unexpected response to GET_INFO")
        m = commands.decode_cbor_response(resp.payload)
        return {
            "protocol_version": m[1],
            "firmware_version": m[2],
            "chip_model": m.get(3, "ESP32-D0WDQ6"),
        }

    def discover(self) -> DiscoveredESP32:
        resp = self._exchange(MsgType.DISCOVER_REQ, commands.encode_discover_req())
        if resp.msg_type != MsgType.DISCOVER_RESP:
            raise ESP32DeviceError("Unexpected response to DISCOVER")
        m = commands.decode_cbor_response(resp.payload)
        return DiscoveredESP32(
            port=self.port,
            credential_id=str(m[1]),
            protocol_version=int(m[2]),
            firmware_version=str(m[3]),
            capabilities=list(m.get(4, [])),
        )

    def get_status(self) -> dict[str, Any]:
        resp = self._exchange(MsgType.GET_STATUS_REQ, commands.encode_get_status_req())
        if resp.msg_type != MsgType.GET_STATUS_RESP:
            raise ESP32DeviceError("Unexpected response to GET_STATUS")
        m = commands.decode_cbor_response(resp.payload)
        return {"paired": bool(m[1]), "host_key_id": m.get(2, ""), "counter": int(m.get(3, 0))}

    def pair_host(
        self,
        *,
        host_key_id: str,
        host_public_key_raw: bytes,
        idp_public_key_raw: bytes,
        idp_kid: str,
    ) -> dict[str, Any]:
        begin_resp = self._exchange(MsgType.PAIR_BEGIN_REQ, commands.encode_pair_begin_req(host_key_id))
        if begin_resp.msg_type != MsgType.PAIR_BEGIN_RESP:
            raise ESP32DeviceError("Unexpected response to PAIR_BEGIN")
        commit_resp = self._exchange(
            MsgType.PAIR_COMMIT_REQ,
            commands.encode_pair_commit_req(host_key_id, host_public_key_raw, idp_public_key_raw, idp_kid),
        )
        if commit_resp.msg_type != MsgType.PAIR_COMMIT_RESP:
            raise ESP32DeviceError("Unexpected response to PAIR_COMMIT")
        m = commands.decode_cbor_response(commit_resp.payload)
        return {"status": m[1], "host_key_id": m[2]}

    def revoke_pairing(self, host_key_id: str) -> dict[str, Any]:
        resp = self._exchange(MsgType.REVOKE_PAIRING_REQ, commands.encode_revoke_pairing_req(host_key_id))
        if resp.msg_type != MsgType.REVOKE_PAIRING_RESP:
            raise ESP32DeviceError("Unexpected response to REVOKE_PAIRING")
        m = commands.decode_cbor_response(resp.payload)
        return {"status": m[1]}

    def enroll_device(
        self,
        *,
        credential_id: str,
        enrollment_nonce: str,
        force: bool = False,
    ) -> dict[str, Any]:
        resp = self._exchange(
            MsgType.ENROLL_REQ,
            commands.encode_enroll_req(credential_id, enrollment_nonce, force=force),
        )
        if resp.msg_type != MsgType.ENROLL_RESP:
            raise ESP32DeviceError("Unexpected response to ENROLL_REQ")
        m = commands.decode_cbor_response(resp.payload)
        return {
            "credential_id": str(m[1]),
            "device_public_key_raw": bytes(m[2]),
            "pop_signature": bytes(m[3]),
            "key_version": int(m.get(4, 1)),
            "sram_ones_pct": int(m.get(5, 50)),
        }

    def authenticate(
        self,
        *,
        credential_id: str,
        transaction_id: str,
        challenge_bytes: bytes,
        idp_signature: bytes,
        idp_signing_kid: str,
        host_key_id: str,
        host_signature: bytes,
    ) -> dict[str, Any]:
        payload = commands.encode_auth_request(
            credential_id=credential_id,
            transaction_id=transaction_id,
            challenge_bytes=challenge_bytes,
            idp_signature=idp_signature,
            idp_signing_kid=idp_signing_kid,
            host_key_id=host_key_id,
            host_signature=host_signature,
        )
        resp = self._exchange(MsgType.AUTH_REQUEST, payload)
        if resp.msg_type != MsgType.AUTH_RESPONSE:
            raise ESP32DeviceError("Unexpected response to AUTH_REQUEST")
        m = commands.decode_cbor_response(resp.payload)
        return {
            "protocol_version": int(m[1]),
            "credential_id": str(m[2]),
            "transaction_id": str(m[3]),
            "device_signature": bytes(m[4]),
            "monotonic_counter": int(m[5]) if 5 in m else None,
            "result_code": str(m.get(6, "OK")),
        }
