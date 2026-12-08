"""Pure-Python RFC 6455 WebSocket server & client over TLS 1.3 (asyncio + ssl)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import ssl
import struct
from typing import Awaitable, Callable
from urllib.parse import urlparse

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MAX_WS_FRAME_BYTES = 1024 * 1024  # 1 MiB safety bound


class WebSocketError(Exception):
    """Raised on WebSocket handshake, framing, or TLS error."""


def _ws_accept_key(key: str) -> str:
    digest = hashlib.sha1((key.strip() + WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


async def _read_http_headers(reader: asyncio.StreamReader) -> tuple[str, dict[str, str]]:
    raw = await reader.readuntil(b"\r\n\r\n")
    text = raw.decode("iso-8859-1")
    lines = text.split("\r\n")
    start_line = lines[0]
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if not line:
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return start_line, headers


def _encode_ws_frame(opcode: int, payload: bytes, *, mask: bool) -> bytes:
    length = len(payload)
    first_byte = 0x80 | (opcode & 0x0F)
    mask_bit = 0x80 if mask else 0x00
    if length < 126:
        header = struct.pack("!BB", first_byte, mask_bit | length)
    elif length <= 0xFFFF:
        header = struct.pack("!BBH", first_byte, mask_bit | 126, length)
    else:
        header = struct.pack("!BBQ", first_byte, mask_bit | 127, length)
    if not mask:
        return header + payload
    mask_key = os.urandom(4)
    masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
    return header + mask_key + masked


async def _read_ws_frame(reader: asyncio.StreamReader, *, expect_masked: bool) -> tuple[int, bytes]:
    b1, b2 = await reader.readexactly(2)
    fin = (b1 & 0x80) != 0
    opcode = b1 & 0x0F
    if not fin:
        raise WebSocketError("Fragmented WebSocket frames are not supported")
    masked = (b2 & 0x80) != 0
    if expect_masked and not masked:
        raise WebSocketError("Client WebSocket frames must be masked")
    length = b2 & 0x7F
    if length == 126:
        (length,) = struct.unpack("!H", await reader.readexactly(2))
    elif length == 127:
        (length,) = struct.unpack("!Q", await reader.readexactly(8))
    if length > MAX_WS_FRAME_BYTES:
        raise WebSocketError(f"WebSocket frame too large: {length}")
    mask_key = await reader.readexactly(4) if masked else b""
    payload = await reader.readexactly(length)
    if masked:
        payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
    return opcode, payload


class WebSocketConn:
    """Bidirectional RFC 6455 text/ping/pong/close WebSocket connection."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, *, is_client: bool):
        self.reader = reader
        self.writer = writer
        self.is_client = is_client
        self._closed = False
        self._send_lock = asyncio.Lock()

    async def send_text(self, text: str) -> None:
        if self._closed:
            raise WebSocketError("WebSocket is closed")
        frame = _encode_ws_frame(0x1, text.encode("utf-8"), mask=self.is_client)
        async with self._send_lock:
            self.writer.write(frame)
            await self.writer.drain()

    async def ping(self, payload: bytes = b"ping") -> None:
        if self._closed:
            return
        frame = _encode_ws_frame(0x9, payload, mask=self.is_client)
        async with self._send_lock:
            self.writer.write(frame)
            await self.writer.drain()

    async def recv_text(self) -> str | None:
        """Read next text message. Returns None on clean close."""
        while not self._closed:
            try:
                opcode, payload = await _read_ws_frame(self.reader, expect_masked=not self.is_client)
            except (asyncio.IncompleteReadError, ConnectionResetError, EOFError):
                self._closed = True
                return None
            if opcode == 0x1:
                return payload.decode("utf-8")
            if opcode == 0x8:  # Close
                await self.close()
                return None
            if opcode == 0x9:  # Ping -> Pong
                pong = _encode_ws_frame(0xA, payload, mask=self.is_client)
                async with self._send_lock:
                    self.writer.write(pong)
                    await self.writer.drain()
            elif opcode == 0xA:  # Pong
                continue
            else:
                raise WebSocketError(f"Unsupported opcode 0x{opcode:x}")
        return None

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            frame = _encode_ws_frame(0x8, b"\x03\xe8", mask=self.is_client)
            async with self._send_lock:
                self.writer.write(frame)
                await self.writer.drain()
        except Exception:
            pass
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:
            pass


def build_tls13_client_context(ca_file: str | None = None) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    if ca_file:
        ctx.load_verify_locations(cafile=ca_file)
    else:
        ctx.load_default_certs()
    return ctx


def build_tls13_server_context(cert_file: str, key_file: str) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    # Disable 0-RTT early data on TLS 1.3 server for replay safety (Sec 7.1)
    if hasattr(ssl, "OP_NO_ANTI_REPLAY"):
        ctx.options |= ssl.OP_NO_ANTI_REPLAY
    if hasattr(ctx, "maximum_early_data"):
        ctx.maximum_early_data = 0
    ctx.load_cert_chain(certfile=cert_file, keyfile=key_file)
    return ctx


async def connect_wss(
    url: str,
    *,
    ssl_context: ssl.SSLContext | None = None,
    ca_file: str | None = None,
    timeout: float = 10.0,
) -> WebSocketConn:
    parsed = urlparse(url)
    if parsed.scheme not in ("wss", "ws"):
        raise WebSocketError(f"Unsupported scheme {parsed.scheme}")
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "wss" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"

    ctx = None
    if parsed.scheme == "wss":
        ctx = ssl_context or build_tls13_client_context(ca_file=ca_file)

    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(host, port, ssl=ctx, server_hostname=host if ctx else None),
        timeout=timeout,
    )
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n"
        f"\r\n"
    ).encode("ascii")
    writer.write(req)
    await writer.drain()

    status_line, headers = await asyncio.wait_for(_read_http_headers(reader), timeout=timeout)
    if " 101 " not in status_line:
        writer.close()
        raise WebSocketError(f"WebSocket upgrade failed: {status_line}")
    if headers.get("sec-websocket-accept") != _ws_accept_key(key):
        writer.close()
        raise WebSocketError("Invalid Sec-WebSocket-Accept header")
    return WebSocketConn(reader, writer, is_client=True)


async def start_wss_server(
    host: str,
    port: int,
    expected_path: str,
    handler: Callable[[WebSocketConn], Awaitable[None]],
    *,
    ssl_context: ssl.SSLContext | None = None,
) -> asyncio.AbstractServer:
    async def _handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            start_line, headers = await asyncio.wait_for(_read_http_headers(reader), timeout=10.0)
            parts = start_line.split(" ")
            if len(parts) < 2 or parts[0] != "GET":
                writer.write(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            req_path = parts[1].split("?")[0]
            if req_path != expected_path:
                writer.write(b"HTTP/1.1 404 Not Found\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            ws_key = headers.get("sec-websocket-key")
            if (
                not ws_key
                or headers.get("upgrade", "").lower() != "websocket"
                or headers.get("sec-websocket-version", "13") != "13"
            ):
                writer.write(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            if "origin" in headers:
                # Agent gateway is native-client only; reject browser cross-origin WebSocket attempts
                writer.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            accept = _ws_accept_key(ws_key)
            resp = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n"
                "\r\n"
            ).encode("ascii")
            writer.write(resp)
            await writer.drain()
            conn = WebSocketConn(reader, writer, is_client=False)
            await handler(conn)
        except Exception:
            try:
                writer.close()
            except Exception:
                pass

    return await asyncio.start_server(_handle_client, host, port, ssl=ssl_context)
