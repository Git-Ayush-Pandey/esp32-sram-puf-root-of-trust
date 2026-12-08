import serial
import time
from pathlib import Path


PORT = "COM3"
BAUD = 115200

OUTPUT_FILE = Path("heap_recon_full.txt")

TIMEOUT_SECONDS = 15


def main():

    print("=" * 72)
    print("ESP32 MEMORY RECONNAISSANCE COLLECTOR")
    print("=" * 72)

    try:
        ser = serial.Serial(
            port=PORT,
            baudrate=BAUD,
            timeout=0.2
        )

    except Exception as exc:

        print(f"ERROR: Could not open {PORT}")
        print(exc)

        return 1


    try:

        time.sleep(1.0)

        ser.reset_input_buffer()

        print()
        print("Sending reconnaissance command: R")
        print("Collecting output...")
        print()

        ser.write(b"R\n")
        ser.flush()


        buffer = bytearray()

        start_time = time.monotonic()

        while True:

            if time.monotonic() - start_time > TIMEOUT_SECONDS:
                break

            chunk = ser.read(4096)

            if chunk:

                buffer.extend(chunk)

                text = buffer.decode(
                    "utf-8",
                    errors="replace"
                )

                if "RECONNAISSANCE COMPLETE" in text:
                    break

            time.sleep(0.01)


        text = buffer.decode(
            "utf-8",
            errors="replace"
        )


        OUTPUT_FILE.write_text(
            text,
            encoding="utf-8"
        )


        print("=" * 72)

        print(
            f"Captured : {len(buffer)} bytes"
        )

        print(
            f"Saved    : {OUTPUT_FILE.resolve()}"
        )

        print("=" * 72)


        if "RECONNAISSANCE COMPLETE" in text:

            print(
                "Status   : COMPLETE"
            )

        else:

            print(
                "Status   : INCOMPLETE"
            )


        print()

        return 0


    finally:

        ser.close()


if __name__ == "__main__":

    raise SystemExit(main())