"""Test tooling (not part of the pull request): hold one joystick board's
serial port open, as a forgotten serial monitor would, and send nothing.

    python hold_port.py <folder holding update_firmware.py> <serial> [seconds]

Opens the port at 115200 baud (not 1200, so the board does not restart),
waits, closes. Nothing is written to the board. Default 120 s.
"""

import sys
import time

if len(sys.argv) < 3:
    sys.exit(__doc__)
sys.path.insert(0, sys.argv[1])
import serial                   # noqa: E402
import update_firmware as u     # noqa: E402

want = sys.argv[2].upper()
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
match = [b for b in u.find_boards() if b[0].upper() == want]
if not match:
    sys.exit("Board %s is not connected." % want)
port = match[0][1]
s = serial.Serial(port, 115200)
print("holding %s (%s) for %.0f s" % (port, want, seconds), flush=True)
time.sleep(seconds)
s.close()
print("released %s" % port, flush=True)
