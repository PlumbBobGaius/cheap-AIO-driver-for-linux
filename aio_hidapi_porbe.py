#!/usr/bin/env python3
# aio_hidapi_probe.py
import hid, time, itertools, sys
from binascii import hexlify

VID = 0xAA88
PID = 0x8666
REPORT_LEN = 64
# small set of plausible headers to try first (expandable)
HEADERS = [
    b"\x01", b"\x02", b"\x03", b"\x04",
    b"\xAA\x55", b"\x55\xAA", b"\xA5\x5A",
    b"\x10", b"\x11", b"\x12", b"\x20",
    b"\x00"
]

# small tail / param candidates
TAILS = [
    b"", b"\x00", b"\x01", b"\x02", b"\xFF",
    b"\x00\x00", b"\x01\x00", b"\x00\x01"
]

# try a few payload lengths (1..8 header+tail)
MAX_TRY_BYTES = 8

def make_payload(h, t, total=REPORT_LEN):
    p = h + t
    p = p[:total]
    return p.ljust(total, b"\x00")

def open_dev():
    d = hid.device()
    d.open(VID, PID)
    d.set_nonblocking(True)
    print("Opened via hidapi:", hex(VID), hex(PID))
    return d

def try_one(dev, payload, wait=0.08):
    try:
        dev.write(payload)  # writes full report (no report-id prepended by hidapi usually)
    except Exception as e:
        # some devices need report-id byte first; try with 0x00 prefix below
        pass
    time.sleep(wait)
    out = []
    for _ in range(6):
        r = dev.read(REPORT_LEN)
        if r:
            out.append(bytes(r))
        time.sleep(0.02)
    return out

def main():
    dev = open_dev()
    seen = set()
    attempts = 0
    start = time.time()
    try:
        for h in HEADERS:
            for t in TAILS:
                payload = make_payload(h, t)
                attempts += 1
                print(f"TRY #{attempts}: HEAD={hexlify(h).upper()} TAIL={hexlify(t).upper()}")
                resp = try_one(dev, payload)
                if resp:
                    for r in resp:
                        hline = hexlify(r).upper().decode()
                        if hline not in seen:
                            print(">>> IN:", hline)
                            seen.add(hline)
                    # after first positive, keep collecting a few more rounds to see sequences
                    for _ in range(6):
                        rr = dev.read(REPORT_LEN)
                        if rr:
                            print(">>> IN:", hexlify(bytes(rr)).upper().decode())
                        time.sleep(0.05)
                # Also try prefixing a report-id 0x00 (some hidapi instances need it)
                payload2 = b"\x00" + payload[0:REPORT_LEN-1]
                try:
                    dev.write(payload2)
                except:
                    pass
                resp2 = []
                time.sleep(0.06)
                for _ in range(4):
                    rr = dev.read(REPORT_LEN)
                    if rr:
                        resp2.append(bytes(rr))
                if resp2:
                    for r in resp2:
                        s = hexlify(r).upper().decode()
                        if s not in seen:
                            print(">>> IN (prefixed):", s)
                            seen.add(s)
        elapsed = time.time() - start
        print(f"Done brute. {attempts} attempts in {elapsed:.1f}s. Found {len(seen)} unique responses.")
        if not seen:
            print("No responses found. Next: run feature-report ioctl brute script.")
    except KeyboardInterrupt:
        print("Interrupted.")
    finally:
        dev.close()

if __name__ == "__main__":
    main()

