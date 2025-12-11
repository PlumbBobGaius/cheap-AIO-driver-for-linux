
#!/usr/bin/env python3
import hid
import time
from datetime import datetime

VENDOR_ID = 0xaa88
PRODUCT_ID = 0x8666

HEADERS = [b"\x01", b"\x02", b"\x03", b"\x04",
           b"\xaa\x55", b"\x55\xaa", b"\xa5\x5a",
           b"\x10", b"\x11", b"\x12", b"\x20", b"\x00"]

TAILS = [b"", b"\x00", b"\x01", b"\x02", b"\xFF",
         b"\x00\x00", b"\x01\x00", b"\x00\x01"]

REPORT_SIZE = 64
POLL_TIMEOUT_S = 1.0
POLL_INTERVAL_S = 0.05

def now():
    return datetime.utcnow().isoformat() + "Z"

def ascii_preview(b: bytes) -> str:
    return ''.join((chr(x) if 32 <= x < 127 else '.') for x in b)

def try_write(dev, packet: bytes) -> bool:
    """Try raw write, then try with leading report-id 0x00."""
    try:
        written = dev.write(packet)
        if written and written > 0:
            return True
    except Exception:
        pass
    try:
        pkt = b"\x00" + packet[:REPORT_SIZE-1]
        written = dev.write(pkt)
        if written and written > 0:
            return True
    except Exception:
        pass
    return False

def poll_input_reports(dev, timeout_s=POLL_TIMEOUT_S):
    """Poll input reports (non-blocking reads) for timeout_s seconds."""
    dev.set_nonblocking(True)
    deadline = time.time() + timeout_s
    found = []
    while time.time() < deadline:
        try:
            data = dev.read(REPORT_SIZE)
        except Exception:
            data = None
        if data:
            b = bytes(data)
            print(f"{now()}  INPUT REPORT: {b.hex()}  ASCII: {ascii_preview(b)}")
            found.append(b)
        else:
            time.sleep(POLL_INTERVAL_S)
    dev.set_nonblocking(False)
    return found

def try_feature_reports(dev):
    """Try reading feature reports with report-id 0 and 1 (common)."""
    # hidapi get_feature_report expects a buffer length; hid.device().get_feature_report exists in some bindings
    # We'll try both report ids and a few lengths.
    for rid in (0, 1):
        for length in (REPORT_SIZE, 32, 16):
            try:
                # Some hid bindings require passing a list/bytearray; hidapi python binding returns bytes
                buf = dev.get_feature_report(rid, length)
                if buf:
                    b = bytes(buf)
                    print(f"{now()}  FEATURE REPORT id={rid} len={length}: {b.hex()}  ASCII: {ascii_preview(b)}")
            except Exception:
                # ignore errors (not all devices support feature reports)
                pass

def send_probe(dev, head: bytes, tail: bytes):
    packet = head + tail
    if len(packet) < REPORT_SIZE:
        packet += b"\x00" * (REPORT_SIZE - len(packet))
    else:
        packet = packet[:REPORT_SIZE]

    print("\n" + "-"*60)
    print(f"{now()}  Sending → HEAD={head.hex()}  TAIL={tail.hex()}  FULL={packet.hex()[:80]}...")
    ok = try_write(dev, packet)
    if not ok:
        print(f"{now()}  Write failed (tried raw and with leading 0x00).")
    else:
        print(f"{now()}  Write succeeded; polling for input reports for {POLL_TIMEOUT_S}s...")
    # Poll input reports (device may send asynchronous input reports)
    poll_input_reports(dev, timeout_s=POLL_TIMEOUT_S)
    # Try feature reports (some devices reply only via feature reports)
    try_feature_reports(dev)
    print(f"{now()}  Probe complete.")

def main():
    try:
        dev = hid.device()
        dev.open(VENDOR_ID, PRODUCT_ID)
    except Exception as e:
        print("Failed to open device:", e)
        return

    print("Opened device", hex(VENDOR_ID), hex(PRODUCT_ID))
    print("Step-by-step probe mode. Type 'y' to send next packet, ENTER to stop.\n")

    counter = 0
    try:
        for head in HEADERS:
            for tail in TAILS:
                counter += 1
                user = input(f"[{counter}] Send HEAD={head.hex()} TAIL={tail.hex()} ? (y/N): ").strip().lower()
                if user != "y":
                    print("Stopping.")
                    dev.close()
                    return
                send_probe(dev, head, tail)
        print("\nDone probing all combinations.")
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        try:
            dev.close()
        except Exception:
            pass
        print("Device closed.")

if __name__ == "__main__":
    main()

