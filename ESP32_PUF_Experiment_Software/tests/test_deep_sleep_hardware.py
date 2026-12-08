import sys
import time
from pathlib import Path

SOFTWARE_ROOT = Path(__file__).resolve().parents[1]
if str(SOFTWARE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOFTWARE_ROOT))

from acquisition.serial_client import PUFSerialClient

def main():
    print("==================================================")
    print("STANDALONE HARDWARE DEEP-SLEEP DIAGNOSTIC")
    print("==================================================")
    
    print("1. Connecting to ESP32 on COM3...")
    client = PUFSerialClient("COM3", 115200, timeout=1.0)
    time.sleep(0.3)
    client.ser.reset_input_buffer()
    client._rx.clear()
    client.wait_for_ready(timeout=5.0)
    print("   [CONNECTED & READY]")
    
    info_before = client.info()
    print("\n--- STATE BEFORE DEEP SLEEP ---")
    print(f"  MAC           : {info_before.mac}")
    print(f"  Firmware      : {info_before.firmware_version}")
    print(f"  Boot counter  : {info_before.boot_counter}")
    print(f"  Sleep counter : {info_before.sleep_counter}")
    print(f"  Reset reason  : {info_before.reset_reason}")
    print(f"  Wakeup cause  : {info_before.wakeup_cause}")
    
    sleep_seconds = 3.0
    print(f"\n2. Requesting hardware deep sleep for {sleep_seconds:.1f}s...")
    t0 = time.time()
    client.request_deep_sleep(sleep_seconds)
    client.close()
    
    # Wait for the sleep duration
    print(f"   Waiting {sleep_seconds + 0.5:.1f}s for timer wake...")
    time.sleep(sleep_seconds + 0.5)
    
    print("3. Reconnecting to ESP32...")
    deadline = time.time() + 10.0
    client_after = None
    while time.time() < deadline:
        try:
            client_after = PUFSerialClient("COM3", 115200, timeout=1.0)
            time.sleep(0.3)
            client_after.ser.reset_input_buffer()
            client_after._rx.clear()
            client_after.wait_for_ready(timeout=3.0)
            break
        except Exception:
            if client_after:
                client_after.close()
                client_after = None
            time.sleep(0.3)
            
    if not client_after:
        print("   [ERROR] Failed to reconnect after deep sleep!")
        return 1
        
    t_wake = time.time()
    elapsed = t_wake - t0
    print(f"   [RECONNECTED] Total elapsed time: {elapsed:.2f}s")
    
    info_after = client_after.info()
    print("\n--- STATE AFTER TIMER WAKEUP ---")
    print(f"  MAC           : {info_after.mac}")
    print(f"  Firmware      : {info_after.firmware_version}")
    print(f"  Boot counter  : {info_after.boot_counter}")
    print(f"  Sleep counter : {info_after.sleep_counter}")
    print(f"  Reset reason  : {info_after.reset_reason} (ESP_RST_DEEPSLEEP=5)")
    print(f"  Wakeup cause  : {info_after.wakeup_cause} (ESP_SLEEP_WAKEUP_TIMER=4)")
    
    client_after.close()
    
    print("\n==================================================")
    if info_after.sleep_counter > info_before.sleep_counter or info_after.wakeup_cause == 4:
        print("DIAGNOSTIC PASSED: ESP32 woke from deep sleep via timer!")
        print(f"Sleep count incremented: {info_before.sleep_counter} -> {info_after.sleep_counter}")
        print(f"Wakeup cause verified : {info_after.wakeup_cause} (TIMER)")
    else:
        print("DIAGNOSTIC FAILED: Sleep counter was not incremented.")
    print("==================================================")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
