"""Windows agent's own check (not part of the payload): how long pyserial's
port listing takes on this computer, port by port. Opens no port."""
import sys
import time

import serial
from serial.tools import list_ports, list_ports_windows

print("pyserial", serial.__version__, "python", sys.version.split()[0])
t0 = last = time.time()
for p in list_ports_windows.iterate_comports():
    now = time.time()
    print("%-6s reached after %6.2f s more   %s" % (p.device, now - last, p.hwid))
    last = now
print("end of the list after %6.2f s more" % (time.time() - last))
print("one listing, total    %6.2f s" % (time.time() - t0))
t1 = time.time()
list_ports.comports()
print("list_ports.comports() %6.2f s (second listing)" % (time.time() - t1))
