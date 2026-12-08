import serial
import time
PORT = "COM3"
BAUD = 115200
LOG = r"logs\runtime\puf_c_runtime_audit.txt"
print("Opening COM3...")
ser = serial.Serial(PORT, BAUD, timeout=1)
print("COM3 opened.")
print("Press EN/RESET on the ESP32 now.")
print("Capturing for 30 seconds...")
end_time = time.time() + 30
with open(LOG, "w", encoding="utf-8") as f:
    while time.time() < end_time:
        line = ser.readline()
        if line:
            text = line.decode("utf-8", errors="replace")
            print(text, end="", flush=True)
            f.write(text)
            f.flush()
ser.close()
print()
print("Capture complete.")
print(f"Saved to: {LOG}")
