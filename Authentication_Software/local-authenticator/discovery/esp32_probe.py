"""Probe candidate serial ports with DISCOVER_REQ and return untrusted discovered device list."""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Callable

from la_logging import get_logger
from device_protocol.esp32_client import (
    DiscoveredESP32,
    ESP32Client,
    SerialTransport,
    close_stale_serial_ports,
    open_serial_transport,
)
from discovery.serial_enumerator import SerialCandidate, enumerate_candidate_ports

logger = get_logger("btp3.la.probe")


def _build_port_diagnostic(cand: SerialCandidate, exc: Exception, baudrate: int) -> dict[str, Any]:
    """Summarize why a candidate serial port failed BTP3 DISCOVER_REQ handshake."""
    err_text = f"{type(exc).__name__}: {exc}"
    err_lower = err_text.lower()
    if isinstance(exc, PermissionError) or any(
        tok in err_lower for tok in ("busy", "permission denied", "operation not permitted", "could not open port", "access is denied")
    ):
        diagnosis = (
            f"Serial port {cand.port} ({cand.description}) is busy or inaccessible. "
            "Close any serial monitor / flasher and check USB permissions."
        )
    else:
        diagnosis = (
            f"USB-serial bridge {cand.port} ({cand.description}) was detected, "
            f"but BTP3 firmware did not respond at {baudrate} baud. "
            "Flash BTP3 esp32-authenticator firmware onto this ESP32 or reset the board."
        )
    transport = "virtual" if (cand.port.startswith("/dev/ttys") or cand.port.startswith("/dev/pts/")) else "usb"
    return {
        "port": cand.port,
        "transport": transport,
        "usb_description": cand.description,
        "usb_serial": cand.serial_number,
        "vid": f"0x{cand.vid:04x}" if cand.vid is not None else "",
        "pid": f"0x{cand.pid:04x}" if cand.pid is not None else "",
        "error": err_text,
        "diagnosis": diagnosis,
    }


def discover_esp32_devices(
    explicit_ports: list[str] | None = None,
    *,
    extra_ports: list[str] | None = None,
    baudrate: int = 115200,
    timeout: float = 2.0,
    transport_factory: Callable[[str, int, float], SerialTransport] = open_serial_transport,
    diagnostics: list[dict[str, Any]] | None = None,
    trace_callback: Callable[[dict[str, Any]], None] | None = None,
    trace_context: dict[str, str] | None = None,
) -> list[DiscoveredESP32]:
    candidates = enumerate_candidate_ports(explicit_ports, extra_ports=extra_ports)
    if not explicit_ports:
        close_stale_serial_ports({c.port for c in candidates})
    found: list[DiscoveredESP32] = []
    for cand in candidates:
        client = ESP32Client(
            cand.port,
            baudrate=baudrate,
            timeout=timeout,
            transport_factory=transport_factory,
            trace_callback=trace_callback,
            trace_context=trace_context,
        )
        try:
            dev = client.discover()
            dev = replace(
                dev,
                usb_serial=cand.serial_number,
                usb_description=cand.description,
            )
            found.append(dev)
            logger.info("Discovered ESP32 candidate on %s (fw=%s)", cand.port, dev.firmware_version)
        except Exception as exc:
            diag = _build_port_diagnostic(cand, exc, baudrate)
            if diagnostics is not None:
                diagnostics.append(diag)
            logger.warning("Port %s (%s) did not respond to BTP3 DISCOVER: %s", cand.port, cand.description, exc)
    return found
