"""USB-UART serial port enumerator filtering for Espressif/CP210x/CH340/FTDI devices."""

from __future__ import annotations

from dataclasses import dataclass

from serial.tools import list_ports

# Common ESP32 USB-UART bridge VIDs (Silicon Labs CP210x, Espressif, WCH CH340, FTDI)
KNOWN_ESP32_VIDS = {
    0x10C4,  # Silicon Labs CP210x
    0x303A,  # Espressif USB-JTAG/Serial
    0x1A86,  # WCH CH340/CH9102
    0x0403,  # FTDI
}


@dataclass(frozen=True)
class SerialCandidate:
    port: str
    description: str
    vid: int | None
    pid: int | None
    serial_number: str = ""


def enumerate_candidate_ports(
    explicit_ports: list[str] | None = None,
    *,
    extra_ports: list[str] | None = None,
) -> list[SerialCandidate]:
    """Return configured explicit ports when specified, otherwise scan VID-matched USB-UART ports + extra PTY ports."""
    seen: set[str] = set()
    candidates: list[SerialCandidate] = []

    if explicit_ports:
        for p in explicit_ports:
            if p and p not in seen:
                seen.add(p)
                candidates.append(SerialCandidate(port=p, description="Configured ESP32 port", vid=None, pid=None, serial_number=""))
        return candidates

    for info in list_ports.comports():
        if info.device in seen:
            continue
        desc_upper = (info.description or "").upper()
        if info.vid in KNOWN_ESP32_VIDS or any(
            tok in desc_upper for tok in ("CP210", "ESP32", "CH340", "CH910", "FT232", "SLAB", "USB-SERIAL", "UART", "JTAG")
        ):
            seen.add(info.device)
            candidates.append(
                SerialCandidate(
                    port=info.device,
                    description=info.description or "USB-UART Serial",
                    vid=info.vid,
                    pid=info.pid,
                    serial_number=getattr(info, "serial_number", None) or "",
                )
            )
    for p in extra_ports or []:
        if p and p not in seen:
            seen.add(p)
            candidates.append(
                SerialCandidate(
                    port=p,
                    description="Virtual C ESP32 Simulator",
                    vid=None,
                    pid=None,
                    serial_number="",
                )
            )
    return candidates
