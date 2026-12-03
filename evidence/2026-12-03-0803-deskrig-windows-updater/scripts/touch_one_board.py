"""Test tooling (not part of the pull request): put ONE joystick board into
its bootloader with the updater's own 1200-baud touch, and stop there.

    python touch_one_board.py <folder holding update_firmware.py> [serial]

This reproduces, without anyone pressing a button, the state the researcher
is in when an update stopped half way: one board showing as an RPI-RP2
drive, nothing written to it. The board stays in its bootloader until an
image is written (python update_firmware.py --bootsel) or its power is
cycled; either brings it back on the firmware it had. Nothing is erased.

Prints how long the drive took to appear, which is the number the updater's
timeouts were guessed for.
"""

import sys
import time

if len(sys.argv) < 2:
    sys.exit(__doc__)
sys.path.insert(0, sys.argv[1])
import update_firmware as u     # noqa: E402

boards = u.find_boards()
print("boards running firmware before:", boards)
if u.find_boot_drives():
    sys.exit("A bootloader drive is already present: %s. Not touching anything."
             % u.find_boot_drives())
if not boards:
    sys.exit("No joystick board found.")
want = sys.argv[2].upper() if len(sys.argv) > 2 else boards[0][0].upper()
match = [b for b in boards if b[0].upper() == want]
if not match:
    sys.exit("Board %s is not connected." % want)
serial_no, port = match[0]

print("touching %s on %s at 1200 baud" % (serial_no, port))
t0 = time.time()
u.touch_1200(port)
gone_at = None
while time.time() - t0 < 75:
    if gone_at is None and not any(b == (serial_no, port) for b in u.find_boards()):
        gone_at = time.time() - t0
        print("serial port gone after %.1f s" % gone_at)
    drives = u.find_boot_drives()
    if drives:
        print("bootloader drive %s after %.1f s" % (drives, time.time() - t0))
        break
    time.sleep(0.1)
else:
    print("NO bootloader drive after 75 s")
print("boards running firmware after:", u.find_boards())
