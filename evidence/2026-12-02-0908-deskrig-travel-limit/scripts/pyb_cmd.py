"""Send protocol lines to one joystick board through the pyboard's raw REPL and
print each reply. No heartbeat is kept, so this is for reads and for commands
that are safe with the motor rail off (status, faults, limits, id, clrfault).

Usage: python pyb_cmd.py <pyboard tty> <uart: 4 = port 1 left, 3 = port 4 right> "status;1" ["faults;2" ...]
Never while pyControl holds the pyboard's port. pyserial only."""
import sys, time, serial
tty, uart, lines = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
s = serial.Serial(tty, 115200, timeout=0.1)
s.write(b"\r\x03\x03"); time.sleep(0.3); s.reset_input_buffer(); s.write(b"\r\x01")
buf, end = b"", time.time() + 3
while time.time() < end and b"raw REPL; CTRL-B to exit" not in buf: buf += s.read(256)
time.sleep(0.1); s.reset_input_buffer()
code = ("from machine import UART\nimport time\n"
        "u = UART(%d, 115200, bits=8, parity=None, stop=1, timeout=50, rxbuf=512)\nu.read()\n" % uart)
for line in lines:
    code += "u.write(b'%s\\n')\ntime.sleep_ms(300)\nprint(repr(u.read()))\n" % line
code += "u.deinit()\n"
s.write(code.encode() + b"\x04")
buf, end = b"", time.time() + 4 + 0.4 * len(lines)
while time.time() < end and buf.count(b"\x04") < 2: buf += s.read(256)
print(buf.split(b"OK", 1)[-1].replace(b"\x04", b"").decode(errors="replace").strip())
s.write(b"\x02"); s.close()
