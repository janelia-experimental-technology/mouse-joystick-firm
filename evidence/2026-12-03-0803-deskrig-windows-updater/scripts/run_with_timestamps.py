"""Test tooling (not part of the pull request): run the updater with the
seconds since start in front of every line it prints, to see how long each
phase takes on this computer.

    python run_with_timestamps.py <folder holding update_firmware.py> [updater options]

    python run_with_timestamps.py C:\\jfw\\v1\\mouse-joystick --yes

The updater's code runs unchanged; only its print function is wrapped, and
(since round 2) what each 1200-baud touch returned is printed in square
brackets: None, or the error text from opening the port. Use this for the
timing run only. The run of record is the plain
`python update_firmware.py`, as the researcher will type it.
"""

import os
import sys
import time

if len(sys.argv) < 2:
    sys.exit(__doc__)
folder = sys.argv[1]
sys.path.insert(0, folder)
import update_firmware as u     # noqa: E402

t0 = time.time()


def say(msg=""):
    print("[%7.2f] %s" % (time.time() - t0, msg), flush=True)


_touch = u.touch_1200


def touch(port):
    result = _touch(port)
    say("  [touch_1200(%s) returned %r]" % (port, result))
    return result


u.say = say
u.touch_1200 = touch
sys.argv = [os.path.join(folder, "update_firmware.py")] + sys.argv[2:]
try:
    code = u.main()
except SystemExit as e:
    code = e.code
say("exit: %r" % (code,))
sys.exit(code if isinstance(code, int) else 1)
