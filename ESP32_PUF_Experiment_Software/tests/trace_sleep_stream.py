import sys
import time
import serial
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.serial_client import PUFSerialClient
from protocol.framing import Frame, MSG_SLEEP, REGION_ALL

def main():
    print("Connecting...")
    client = PUFSerialClient("COM3", 115200, timeout=0.5)
    time.sleep(0.3)
    client.ping()
    time.sleep(0.2)
    client.wait_for_ready(timeout=3.0)
    print("Initial Info:")
    info1 = client.info()
    print("Info 1:", info1)
    
    print("\nSending MSG_SLEEP for 3 seconds...")
    client.request_deep_sleep(3.0)
    
    # Keep serial port open and continuously log incoming raw bytes!
    print("Listening to raw serial stream during/after deep sleep for 8 seconds...")
    t0 = time.time()
    rx_bytes = bytearray()
    while time.time() - t0 < 8.0:
        chunk = client.ser.read(max(1, client.ser.in_waiting or 1))
        if chunk:
            rx_bytes.extend(chunk)
            print(f"[{time.time() - t0:.2f}s] Received {len(chunk)} bytes: {chunk[:40]}")
        time.sleep(0.05)
        
    print(f"\nTotal received {len(rx_bytes)} bytes.")
    client.close()
    return 0

if __name__ == "__main__":
    main()
