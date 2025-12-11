#!/usr/bin/env python3
import hid
import time

VID = 0xAA88
PID = 0x8666

REPORT_SIZE = 64

def main():
    d = hid.device()
    d.open(VID, PID)

    print("Testing which byte position affects LCD…")
    print("Each test sends exactly ONE non-zero byte.")

    for pos in range(64):
        pkt = [0]*64
        pkt[pos] = pos  # unique value per position

        print(f"\nSending: byte[{pos}] = {pos}")
        d.write(pkt)
        time.sleep(0.5)

        input("What number did the LCD show? (press ENTER to continue) ")

    d.close()

if __name__ == "__main__":
    main()

