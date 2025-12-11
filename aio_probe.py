#!/usr/bin/env python3
import os
import fcntl
import time

DEVICE = "/dev/hidraw3"  # adjust if needed
REPORT_LEN = 64          # packet size

# Some HID magic constants
HIDIOCSFEATURE_64 = 0xC0404806
HIDIOCGFEATURE_64 = 0xC0404807

def open_device(path):
    fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    return fd

def read_packet(fd):
    try:
        data = os.read(fd, REPORT_LEN)
        if data:
            print("IN:", data.hex(" ").upper())
            return data
    except BlockingIOError:
        pass
    return None

def send_packet(fd, payload: bytes):
    if len(payload) > REPORT_LEN:
        raise ValueError("Payload too long")

    buf = payload.ljust(REPORT_LEN, b'\x00')

    print("OUT:", buf.hex(" ").upper())

    # Write raw HID output report (interrupt OUT)
    os.write(fd, buf)


def main():
    print("Opening", DEVICE)
    fd = open_device(DEVICE)

    # A list of common probe commands used by cheap AIO LCD modules
    probes = [
        bytes.fromhex("01 00"),
        bytes.fromhex("01 02 00 00"),
        bytes.fromhex("AA 55 01 00 00 00 00 00"),
        bytes.fromhex("AA BB CC DD"),
    ]

    print("Sending probes…")
    for p in probes:
        send_packet(fd, p)
        time.sleep(0.2)

        # Read any incoming responses
        for _ in range(5):
            read_packet(fd)
            time.sleep(0.05)

    print("Now reading packets continuously…")
    try:
        while True:
            read_packet(fd)
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("Done.")

if __name__ == "__main__":
    main()

