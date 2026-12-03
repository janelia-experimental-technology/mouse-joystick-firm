"""Test tooling (not part of the pull request): dump what the updater's
discovery has to work from on this computer. Reads only; opens no port.

    python inventory.py

Prints the Python and pyserial versions, every serial port pyserial lists
with the fields the updater uses (vid, pid, serial_number), and on Windows
every drive letter with its type, its label and how long Windows took to
answer for it.
"""

import platform
import sys
import time

import serial
from serial.tools import list_ports

print("python      ", sys.version.replace("\n", " "))
print("executable  ", sys.executable)
print("platform    ", platform.platform())
print("pyserial    ", serial.__version__)
print("stdout      ", "encoding=%s isatty=%s" % (sys.stdout.encoding, sys.stdout.isatty()))
print()

ports = sorted(list_ports.comports(), key=lambda p: p.device)
print("serial ports: %d" % len(ports))
for p in ports:
    print("PORT", p.device)
    for key in ("vid", "pid", "serial_number", "location", "manufacturer",
                "product", "interface", "description", "hwid"):
        value = getattr(p, key, None)
        if key in ("vid", "pid") and value is not None:
            value = "0x%04X" % value
        print("    %-14s %r" % (key, value))
print()

if sys.platform.startswith("win"):
    import ctypes
    k32 = ctypes.windll.kernel32
    k32.SetErrorMode(0x0001)
    kinds = {0: "unknown", 1: "no_root_dir", 2: "removable", 3: "fixed",
             4: "remote", 5: "cdrom", 6: "ramdisk"}
    mask = k32.GetLogicalDrives()
    for i in range(26):
        if not mask & (1 << i):
            continue
        root = "%s:\\" % chr(ord("A") + i)
        kind = k32.GetDriveTypeW(ctypes.c_wchar_p(root))
        label = ctypes.create_unicode_buffer(261)
        t0 = time.time()
        ok = k32.GetVolumeInformationW(ctypes.c_wchar_p(root), label, 261,
                                       None, None, None, None, 0)
        print("DRIVE %s type=%d (%s) label_ok=%d label=%r answered in %.3f s"
              % (root, kind, kinds.get(kind, "?"), ok, label.value, time.time() - t0))
else:
    print("(not Windows: no drive-letter table)")
