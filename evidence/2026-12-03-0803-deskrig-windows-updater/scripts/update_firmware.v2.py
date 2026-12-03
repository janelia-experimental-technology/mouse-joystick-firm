#!/usr/bin/env python3
"""
update_firmware.py
===============================================================================
Put the firmware in this folder on the rig's mouse-joystick boards, from the
rig PC, over the boards' own USB cables. Windows, macOS and Linux; needs only
Python 3 and pyserial (the `pycontrol` conda environment has both).

    conda activate pycontrol
    F:
    cd F:\\repos\\joystick-rig\\firmware\\mouse-joystick
    python update_firmware.py --list      (what is connected; changes nothing)
    python update_firmware.py             (update every board, one at a time)

What it does, per board: asks the board to restart into its bootloader (the
"1200 baud touch": opening its USB serial port at 1200 baud), waits for the
bootloader's USB drive (`RPI-RP2`) to appear, copies the .uf2 onto it, and
waits for the board to come back under its own serial number. Nothing is
pressed and no cable is moved. It then offers to read each board's version
and travel limits back through the pyControl pyboard, which is the only place
the boards say what they run (they print nothing on USB).

Before running it: stop any pyControl task (a board that restarts mid-session
drops its motor rail, as on any fault). The 36 V supply can stay on; the
motors are unpowered from the restart until a task raises the rail again.

    --list              show the boards, bootloader drives and the pyboard
    --serial S          only the board with this serial (repeat for several)
    --uf2 FILE          a different image (default: the one firmware.json names)
    --bootsel           a board is already in its bootloader (put there by
                        hand, see README.md): copy the image to that drive
    --verify            only read versions and limits back through the pyboard
    --no-verify         do not offer the read-back
    --yes               do not ask before starting

README.md in this folder has the procedure, what to expect, and what to do
when a board does not answer the touch. Tested at the desk rig on Linux
(2026-12-02) and on Windows 11 (2026-12-03); the macOS path was written from
the platform documentation and has not been run.
===============================================================================
"""

import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("pyserial is missing. Use the pycontrol environment (conda activate pycontrol)\n"
             "or install it: python -m pip install pyserial")

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "firmware.json")

BOARD_VID, BOARD_PID = 0x2E8A, 0xF00A       # the firmware's own USB identity
PYBOARD_VID = 0xF055                        # MicroPython pyboard
BOOT_LABEL = "RPI-RP2"                      # the RP2040 bootloader's drive
BOOT_INFO = "INFO_UF2.TXT"                  # a file every such drive carries

TOUCH_TIMEOUT_S = 12        # port gone and drive present after the touch
DRIVE_TIMEOUT_S = 60        # Windows installs a driver the first time
RETURN_TIMEOUT_S = 30       # image written, board back on USB
# Breakout 1.2 port -> pyboard UART, as in hardware_definition_joystick.py.
PYBOARD_UARTS = (("left", "port 1", 4), ("right", "port 4", 3))


def say(msg=""):
    print(msg, flush=True)


# ------------------------------------------------------------------ discovery

def find_boards():
    """The joystick boards running their firmware: [(serial, port)]."""
    boards = []
    for p in list_ports.comports():
        if p.vid == BOARD_VID and p.pid == BOARD_PID:
            boards.append((p.serial_number or "", p.device))
    return sorted(boards)


def find_pyboard():
    ports = [p.device for p in list_ports.comports() if p.vid == PYBOARD_VID]
    return ports[0] if len(ports) == 1 else None


def _windows_boot_drives():
    import ctypes
    k32 = ctypes.windll.kernel32
    k32.SetErrorMode(0x0001)                # no "insert a disk" dialogs
    drives, mask = [], k32.GetLogicalDrives()
    for i in range(26):
        if not mask & (1 << i):
            continue
        root = "%s:\\" % chr(ord("A") + i)
        # Removable (2) and fixed (3) drives only: asking a mapped network
        # drive for its label can block for many seconds when the server is
        # away, and this runs four times a second while waiting for a board.
        if k32.GetDriveTypeW(ctypes.c_wchar_p(root)) not in (2, 3):
            continue
        label = ctypes.create_unicode_buffer(261)
        ok = k32.GetVolumeInformationW(ctypes.c_wchar_p(root), label, 261,
                                       None, None, None, None, 0)
        if ok and label.value == BOOT_LABEL:
            drives.append(root)
    return drives


def _linux_mount_boot_drives():
    """Mount a bootloader drive the desktop did not mount itself."""
    for dev in glob.glob("/dev/disk/by-label/%s*" % BOOT_LABEL):
        real = os.path.realpath(dev)
        with open("/proc/mounts") as f:
            if any(line.split()[0] == real for line in f):
                continue
        try:
            subprocess.run(["udisksctl", "mount", "-b", real], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass


def find_boot_drives():
    """Mounted RP2040 bootloader drives, as paths a file can be copied into."""
    if sys.platform.startswith("win"):
        candidates = _windows_boot_drives()
    elif sys.platform == "darwin":
        candidates = glob.glob("/Volumes/%s*" % BOOT_LABEL)
    else:
        _linux_mount_boot_drives()
        candidates = []
        with open("/proc/mounts") as f:
            for line in f:
                mount = line.split()[1].replace("\\040", " ")
                if os.path.basename(mount).startswith(BOOT_LABEL):
                    candidates.append(mount)
    return sorted(d for d in candidates if os.path.exists(os.path.join(d, BOOT_INFO)))


def wait_for(what, condition, timeout_s):
    """Poll `condition` until it returns something true; None on timeout."""
    say("    waiting for %s" % what)
    end = time.time() + timeout_s
    while time.time() < end:
        got = condition()
        if got:
            return got
        time.sleep(0.25)
    return None


# ---------------------------------------------------------------------- image

def load_image(path_override):
    """(path, expected version or None, manifest dict)."""
    manifest = {}
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
    if path_override:
        path = path_override
        if not os.path.exists(path):
            sys.exit("No such file: %s" % path)
        say("Image %s (not the bundled one: no checksum or version to compare)" % path)
        return path, None, manifest
    if not manifest:
        sys.exit("firmware.json is missing from %s and no --uf2 was given." % HERE)
    path = os.path.join(HERE, manifest["file"])
    if not os.path.exists(path):
        sys.exit("firmware.json names %s, which is not in %s." % (manifest["file"], HERE))
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != manifest["sha256"]:
        sys.exit("The image does not match firmware.json:\n  file   %s\n  listed %s\n"
                 "Nothing was written. Get a fresh copy of this folder (git status, git pull)."
                 % (digest, manifest["sha256"]))
    say("Image %s, firmware %s, checksum ok" % (manifest["file"], manifest["version"]))
    return path, manifest["version"], manifest


# ------------------------------------------------------------------- flashing

def touch_1200(port):
    """Ask running firmware to restart into the bootloader. Returns None, or
    the error text when the port could not be opened or driven. An error is
    not a failure by itself: the board can leave USB while its port is still
    being opened, and then the error is the board obeying. It matters only
    if the board is still there afterwards."""
    try:
        s = serial.Serial()
        s.port = port
        s.baudrate = 1200
        s.open()
        time.sleep(0.1)
        s.dtr = False
        time.sleep(0.1)
        s.close()
    except (serial.SerialException, OSError) as e:
        return str(e)
    return None


def copy_image(image, drive):
    with open(image, "rb") as f:
        data = f.read()
    target = os.path.join(drive, "firmware.uf2")
    try:
        with open(target, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        # The bootloader restarts the board as the last block lands, so the
        # drive can go away under the final flush. The board coming back is
        # the test, not this.
        say("    (the drive went away while the copy finished: %s)" % e.__class__.__name__)


def flash_board(serial_no, port, image):
    """One board from running firmware to the new image. True when it is back."""
    label = serial_no or port
    say("")
    say("Board %s on %s" % (label, port))
    before = set(find_boot_drives())
    if before:
        say("  A bootloader drive is already present (%s); see --bootsel. Skipped." % ", ".join(before))
        return False
    say("  restarting it into the bootloader")
    error = touch_1200(port)
    drive = wait_for("the %s drive" % BOOT_LABEL, lambda: find_boot_drives(), TOUCH_TIMEOUT_S)
    if not drive:
        still_running = any(s == serial_no and p == port for s, p in find_boards())
        if still_running:
            if error:
                say("  The board did not restart, and its port could not be opened:")
                say("    %s" % error)
                say("  If another program has %s open, close it. Trying once more." % port)
            else:
                say("  The board ignored the restart request. Trying once more.")
            touch_1200(port)
        drive = wait_for("the %s drive" % BOOT_LABEL, lambda: find_boot_drives(), DRIVE_TIMEOUT_S)
    if not drive:
        say("  No bootloader drive appeared. The board is untouched if it is still listed by --list.")
        say("  README.md, \"A board does not restart\", has the by-hand way.")
        return False
    if len(drive) > 1:
        say("  More than one bootloader drive (%s): cannot tell them apart. Stopped." % ", ".join(drive))
        return False
    say("  writing the image to %s" % drive[0])
    copy_image(image, drive[0])
    return wait_back(serial_no)


def wait_back(serial_no):
    def back():
        if find_boot_drives():
            return None
        boards = find_boards()
        if serial_no:
            return [b for b in boards if b[0] == serial_no]
        return boards
    got = wait_for("the board to come back", back, RETURN_TIMEOUT_S)
    if not got:
        say("  The board did not come back on USB. If %s is still listed, the copy did not finish:" % BOOT_LABEL)
        say("  run again with --bootsel.")
        return False
    say("  back as %s on %s" % (got[0][0] or "(no serial)", got[0][1]))
    return True


def flash_bootsel(image):
    """A board already in its bootloader, put there by hand."""
    drives = find_boot_drives()
    if len(drives) != 1:
        say("--bootsel needs exactly one %s drive; found %d." % (BOOT_LABEL, len(drives)))
        return False
    known = set(find_boards())
    say("Writing the image to %s" % drives[0])
    copy_image(image, drives[0])

    def new_board():
        if find_boot_drives():
            return None
        return [b for b in find_boards() if b not in known]
    got = wait_for("the board to come back", new_board, RETURN_TIMEOUT_S)
    if not got:
        say("The board did not come back on USB.")
        return False
    say("Back as %s on %s" % (got[0][0] or "(no serial)", got[0][1]))
    return True


# ------------------------------------------------------------------ read-back

def _raw_repl_exec(s, code, timeout_s=6.0):
    s.write(code.encode() + b"\x04")
    buf, end = b"", time.time() + timeout_s
    while time.time() < end and buf.count(b"\x04") < 2:
        buf += s.read(256)
    if b"OK" not in buf or buf.count(b"\x04") < 2:
        raise RuntimeError("no answer from the pyboard: %r" % buf[-120:])
    out, _, rest = buf.split(b"OK", 1)[1].partition(b"\x04")
    err = rest.split(b"\x04", 1)[0]
    if err.strip():
        raise RuntimeError("pyboard error: %s" % err.decode(errors="replace").strip())
    return out.decode(errors="replace")


def read_back(pyboard_port):
    """Ask each board for `id` and `limits` over its RJ-45, through the pyboard.
    Reads only; the boards' state does not change. {side: {field: value}}."""
    result = {}
    s = serial.Serial(pyboard_port, 115200, timeout=0.1)
    try:
        s.write(b"\r\x03\x03")
        time.sleep(0.3)
        s.reset_input_buffer()
        s.write(b"\r\x01")
        buf, end = b"", time.time() + 3
        while time.time() < end and b"raw REPL; CTRL-B to exit" not in buf:
            buf += s.read(256)
        if b"raw REPL; CTRL-B to exit" not in buf:
            raise RuntimeError("the pyboard did not enter its raw REPL: %r" % buf[-120:])
        time.sleep(0.1)
        s.reset_input_buffer()
        for side, port_name, uart in PYBOARD_UARTS:
            out = _raw_repl_exec(s,
                "from machine import UART\nimport time\n"
                "u = UART(%d, 115200, bits=8, parity=None, stop=1, timeout=50, rxbuf=512)\n"
                "u.read()\n"
                "u.write(b'id;1\\n')\ntime.sleep_ms(300)\nprint(repr(u.read()))\n"
                "u.write(b'limits;2\\n')\ntime.sleep_ms(300)\nprint(repr(u.read()))\n"
                "u.deinit()\n" % uart)
            fields = {}
            for chunk in out.replace("\\n", ";").replace("'", ";").split(";"):
                if "=" in chunk:
                    k, _, v = chunk.partition("=")
                    fields.setdefault(k.strip(), v.strip())
            result[side] = {"where": port_name, "fields": fields, "raw": out.strip()}
    finally:
        try:
            s.write(b"\x02")
            s.close()
        except (serial.SerialException, OSError):
            pass
    return result


def report_read_back(result, expected_version, manifest):
    ok = True
    for side, _, _ in PYBOARD_UARTS:
        r = result.get(side, {})
        f = r.get("fields", {})
        if "fw" not in f:
            say("  %-5s (%s): no answer. Is the board's RJ-45 cable in and the board on USB or 36 V?"
                % (side, r.get("where", "?")))
            ok = False
            continue
        line = "  %-5s (%s): serial %s  fw %s  travel %s .. %s deg" % (
            side, r["where"], f.get("serial", "?"), f["fw"],
            f.get("travel_lo", "?"), f.get("travel_hi", "?"))
        if expected_version and f["fw"] != expected_version:
            line += "   <-- expected %s" % expected_version
            ok = False
        want_lo = manifest.get("travel_lo")
        if expected_version and want_lo is not None and "travel_lo" in f:
            if abs(float(f["travel_lo"]) - float(want_lo)) > 1e-6:
                line += "   <-- expected travel_lo %s" % want_lo
                ok = False
        say(line)
    return ok


def verify(expected_version, manifest, ask):
    port = find_pyboard()
    if not port:
        say("")
        say("No single pyboard found on USB, so the versions were not read back. The first lines a")
        say("joystick task prints name each board's firmware (\"L board <serial> fw <version>\").")
        return None
    if ask:
        say("")
        say("Read the versions back through the pyboard on %s?" % port)
        say("pyControl must NOT be connected to it: close the GUI or press Disconnect first.")
        if input("  [y/N] ").strip().lower() not in ("y", "yes"):
            say("Skipped. The first lines a joystick task prints name each board's firmware.")
            return None
    say("")
    say("Reading back through the pyboard on %s" % port)
    try:
        result = read_back(port)
    except (serial.SerialException, OSError, RuntimeError) as e:
        say("  Could not: %s" % e)
        say("  If pyControl holds the port, disconnect it and run: python update_firmware.py --verify")
        return None
    return report_read_back(result, expected_version, manifest)


# ----------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--serial", action="append", default=[])
    ap.add_argument("--uf2", default=None)
    ap.add_argument("--bootsel", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()

    boards, drives, pyboard = find_boards(), find_boot_drives(), find_pyboard()
    if args.list:
        say("Joystick boards running firmware: %d" % len(boards))
        for serial_no, port in boards:
            say("  %s  %s" % (serial_no or "(no serial reported)", port))
        say("Boards in their bootloader (%s drives): %d" % (BOOT_LABEL, len(drives)))
        for d in drives:
            say("  %s" % d)
        say("pyControl pyboard: %s" % (pyboard or "not found (or more than one)"))
        say("Python %s, pyserial %s" % (sys.version.split()[0], serial.__version__))
        return 0

    image, version, manifest = load_image(args.uf2)

    if args.verify:
        return 0 if verify(version, manifest, ask=False) else 1

    if args.bootsel:
        done = flash_bootsel(image)
        if done and not args.no_verify:
            verify(version, manifest, ask=not args.yes)
        return 0 if done else 1

    if args.serial:
        wanted = [s.upper() for s in args.serial]
        missing = [s for s in wanted if s not in [b[0].upper() for b in boards]]
        if missing:
            sys.exit("Not connected: %s (python update_firmware.py --list)" % ", ".join(missing))
        boards = [b for b in boards if b[0].upper() in wanted]
    if not boards:
        sys.exit("No joystick board found on USB. Check the boards' USB cables, then --list.\n"
                 "A board already in its bootloader (an %s drive) is updated with --bootsel." % BOOT_LABEL)
    if drives:
        sys.exit("An %s drive is already present (%s): a board is in its bootloader.\n"
                 "Finish that one first: python update_firmware.py --bootsel" % (BOOT_LABEL, ", ".join(drives)))

    say("")
    say("About to update %d board(s), one at a time:" % len(boards))
    for serial_no, port in boards:
        say("  %s  %s" % (serial_no or "(no serial reported)", port))
    say("Stop any running pyControl task first: a board restarts during its update and its")
    say("motor is unpowered until a task raises the rail again.")
    if not args.yes and input("Start? [y/N] ").strip().lower() not in ("y", "yes"):
        say("Nothing was changed.")
        return 0

    results = []
    for serial_no, port in boards:
        results.append((serial_no or port, flash_board(serial_no, port, image)))

    say("")
    say("Summary")
    for label, ok in results:
        say("  %s  %s" % (label, "updated" if ok else "NOT updated"))
    all_ok = all(ok for _, ok in results)
    verified = None
    if all_ok and not args.no_verify:
        verified = verify(version, manifest, ask=not args.yes)
    if all_ok and verified is not False:
        say("")
        say("Done. Record the version in setup_log.md (README.md has the entry to paste).")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
