#!/usr/bin/env python3
import hid
import time

VENDOR_ID  = 0xAA88
PRODUCT_ID = 0x8666

REPORT_SIZE = 64  # your device uses 64-byte interrupt reports

def pad(data):
    """Pad data to 64 bytes."""
    return data + bytes([0] * (REPORT_SIZE - len(data)))

def send_packet(dev, hexstr):
    """Send a packet from hex string."""
    try:
        raw = bytes.fromhex(hexstr)
    except ValueError:
        print("❌ Invalid hex. Example: AA55 01 00")
        return

    if len(raw) > 64:
        print("❌ Packet too long (max 64 bytes).")
        return

    pkt = pad(raw)
    print(f"➡ Sending ({len(raw)} bytes):", pkt.hex().upper())
    dev.write(pkt)

def probe(dev):
    """Simple probe to send HEAD/TAIL combos."""
    heads = [b"01", b"02", b"03", b"AA55", b"55AA"]
    tails = [b"", b"00", b"01", b"02", b"FF"]

    for h in heads:
        for t in tails:
            hex_send = (h + t).decode()
            print(f"\n=== Sending HEAD={h} TAIL={t} ===")
            send_packet(dev, hex_send)
            input("Press ENTER for next…")

def main():
    print("Opening HID device…")

    try:
        dev = hid.device()
        dev.open(VENDOR_ID, PRODUCT_ID)
        print(f"✔ Opened 0x{VENDOR_ID:04X}:0x{PRODUCT_ID:04X}")
    except Exception as e:
        print("❌ Failed to open HID device:", e)
        return

    while True:
        print("\nChoose action:")
        print(" 1 = Manual hex send")
        print(" 2 = Run HEAD/TAIL probe")
        print(" q = Quit")
        choice = input("> ").strip().lower()

        if choice == "1":
            hexdat = input("Enter HEX bytes (example: AA 55 01 00): ")
            hexdat = hexdat.replace(" ", "")
            send_packet(dev, hexdat)

        elif choice == "2":
            probe(dev)

        elif choice == "q":
            break

        else:
            print("❓ Invalid choice")

    dev.close()
    print("Goodbye.")

if __name__ == "__main__":
    main()

