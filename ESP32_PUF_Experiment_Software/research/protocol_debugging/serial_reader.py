import serial
port = serial.Serial("COM3", 115200, timeout=1)
print("Connected to COM3. Press Ctrl+C to stop.")
with open("sram_recon.txt", "a", encoding="utf-8") as f:
    try:
        while True:
            line = port.readline()
            if line:
                text = line.decode("utf-8", errors="replace")
                print(text, end="")
                f.write(text)
                f.flush()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        port.close()
