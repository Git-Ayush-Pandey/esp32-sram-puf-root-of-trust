import serial
import time

PORT = "COM3"
BAUD = 115200
OUTPUT = "sram_output.txt"

ser = serial.Serial(
    port=PORT,
    baudrate=BAUD,
    timeout=1
)

print(f"Connected to {PORT} at {BAUD} baud")
print(f"Saving output to {OUTPUT}")
print("Press Ctrl+C to stop.\n")

with open(OUTPUT, "a", encoding="utf-8") as f:
    try:
        while True:
            data = ser.readline()

            if data:
                text = data.decode("utf-8", errors="replace")
                print(text, end="")
                f.write(text)
                f.flush()

    except KeyboardInterrupt:
        print("\nStopped.")

    finally:
        ser.close()
        print("Serial port closed.")