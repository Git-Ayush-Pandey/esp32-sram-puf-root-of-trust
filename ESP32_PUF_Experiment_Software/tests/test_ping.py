import struct
import time

import serial

from common.config import (
    PUF_MAGIC,
    PUF_PROTOCOL_VERSION,
)

from protocol.framing import (
    MSG_PING,
    REGION_ALL,
    crc32_ieee,
)


HEADER_FORMAT = "<IBBBBIIIH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
CRC_SIZE = 4


def main():
    s = serial.Serial(
        "COM3",
        115200,
        timeout=0.2,
    )

    time.sleep(1)

    startup = s.read(8192)
    print("Startup/READY bytes:", len(startup))

    header = struct.pack(
        HEADER_FORMAT,
        PUF_MAGIC,
        PUF_PROTOCOL_VERSION,
        MSG_PING,
        REGION_ALL,
        0,
        0,
        0,
        1,
        0,
    )

    packet = header + struct.pack(
        "<I",
        crc32_ieee(header),
    )

    print("PING packet:", packet.hex(" "))
    print("PING sent.")

    s.write(packet)
    s.flush()

    data = bytearray()
    deadline = time.time() + 3

    while time.time() < deadline:
        chunk = s.read(4096)

        if chunk:
            data.extend(chunk)

    s.close()

    print("Response bytes:", len(data))
    print("Response HEX:", data[:128].hex(" "))

    ready_magic = struct.pack(
        "<I",
        PUF_MAGIC,
    )

    if ready_magic in data:
        print("READY MAGIC: True")
        print("RESULT: PING TEST PASSED")
    else:
        print("READY MAGIC: False")
        print("RESULT: PING TEST FAILED")
        raise SystemExit(1)


if __name__ == "__main__":
    main()