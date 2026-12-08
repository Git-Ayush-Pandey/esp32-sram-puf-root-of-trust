import serial
import time
s = serial.Serial("COM3", 115200, timeout=0.2)
print("COM3 opened")
print("Waiting for ESP32 output...")
data = bytearray()
deadline = time.time() + 5
while time.time() < deadline:
    chunk = s.read(4096)
    if chunk:
        data.extend(chunk)
s.close()
print("BYTES:", len(data))
print("HEX:", data[:128].hex(" "))
print("MAGIC FOUND:", bytes.fromhex("ad de 55 aa") in data)
