import struct
import time
import serial

MAGIC = 0xAA55DEAD
VERSION = 1
MSG_INFO = 0x01
MSG_PING = 0x03
MSG_SLEEP = 0x20
REGION_ALL = 0xFF

def crc32_ieee(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for x in data:
        crc ^= x
        for _ in range(8):
            mask = -(crc & 1)
            crc = (crc >> 1) ^ (0xEDB88320 & mask)
    return (~crc) & 0xFFFFFFFF

def make_frame(msg_type: int, payload: bytes = b"") -> bytes:
    h = struct.pack(
        "<IBBBBIIIH",
        MAGIC,
        VERSION,
        msg_type,
        REGION_ALL,
        0,
        0,
        0,
        1,
        len(payload),
    )
    raw = h + payload
    crc = crc32_ieee(raw)
    return raw + struct.pack("<I", crc)

def main():
    print("Opening COM3...")
    s = serial.Serial("COM3", 115200, timeout=0.1)
    time.sleep(1.0)
    # Read boot banner
    boot_bytes = s.read(8192)
    print("Initial boot output len:", len(boot_bytes))
    
    # Send INFO
    print("Sending INFO...")
    s.write(make_frame(MSG_INFO))
    s.flush()
    time.sleep(0.5)
    info_resp = s.read(8192)
    print("INFO response len:", len(info_resp), "HEX:", info_resp[:80].hex(" "))
    
    # Send SLEEP (3000 ms)
    sleep_ms = 3000
    sleep_payload = struct.pack("<I", sleep_ms)
    print(f"Sending SLEEP for {sleep_ms} ms...")
    s.write(make_frame(MSG_SLEEP, sleep_payload))
    s.flush()
    
    # Now monitor continuously for 8 seconds
    t0 = time.time()
    stream = bytearray()
    print("Monitoring serial stream across deep sleep...")
    while time.time() - t0 < 8.0:
        c = s.read(s.in_waiting or 1)
        if c:
            stream.extend(c)
            print(f"[{time.time()-t0:.2f}s] +{len(c)} bytes: {c[:50]}")
        time.sleep(0.05)
        
    print("\nTotal post-sleep bytes received:", len(stream))
    print("Post-sleep HEX:", stream[:120].hex(" "))
    
    # Query INFO again
    print("\nQuerying INFO after wake...")
    s.write(make_frame(MSG_INFO))
    s.flush()
    time.sleep(0.5)
    info_resp2 = s.read(8192)
    print("Post-wake INFO response len:", len(info_resp2), "HEX:", info_resp2[:80].hex(" "))
    
    s.close()

if __name__ == "__main__":
    main()
