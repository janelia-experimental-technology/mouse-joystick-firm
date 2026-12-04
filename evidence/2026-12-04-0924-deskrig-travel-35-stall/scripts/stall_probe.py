#!/usr/bin/env python3
"""Drive one desk-rig lever into its far hard stop on purpose and record what the board does.

Bench tool for the question "what happens when the commandable travel reaches past a stop".
Through the pyboard's raw REPL (pyserial on the host), one board at a time: Breakout port 1 =
UART(4) = left, port 4 = UART(3) = right. Never while pyControl holds the pyboard's port.

A step list is run on the pyboard. While a move is in flight the program sends `status` every
20 ms in place of the 40 ms ping, so the log has the encoder (`angle`), the ramp generator
(`xactual`) and the board clock (`t`, microseconds) through the stall.

Steps (a Python list given with --steps, or one of the presets below with --preset):
  ("move", deg)            moveto, then wait for ev;TARGET or ev;FAULT; status after either
  ("recover",)             status, faults, clrfault, hv on, home, wait HOMED, arm
  ("past_stop", [d, ...])  for each d: move to (the stop found by the last faulted move) - d,
                           i.e. d degrees beyond it; recover after a fault, else back off to
                           10 deg short of the stop
  ("pause", ms)
The program starts with clrfault, id, limits, hv on, home, arm and ends with a park at 0,
disarm, hv off, whatever happened in between.

Log lines: <pyboard ms> > command | < line from the board | H note.

Usage: stall_probe.py --board left|right --preset survey|band|repeat [--pyb TTY] > log
"""
import argparse, glob, sys, time
import serial

UARTS = {"left": 4, "right": 3}

PRESETS = {
    # one move into the stop from the park, the recovery, and a move after it
    "survey": [("move", -35.0), ("move", -75.0), ("recover",), ("move", -20.0)],
    # the same, then targets a little beyond the stop that was found
    "band": [("move", -75.0), ("recover",), ("past_stop", [0.3, 0.6, 1.0, 1.5, 2.0, 3.0, 4.5])],
    # the stop met four times over, a present and a park between
    "repeat": [("move", -75.0), ("recover",), ("move", -20.0), ("move", 0.0),
               ("move", -75.0), ("recover",), ("move", -20.0), ("move", 0.0),
               ("move", -75.0), ("recover",), ("move", -20.0), ("move", 0.0),
               ("move", -75.0), ("recover",), ("move", -20.0)],
}

PROGRAM = r'''
from machine import UART
import time
U = UART(%(uart)d, 115200, bits=8, parity=None, stop=1, timeout=0, rxbuf=2048)
U.read()
SEQ = [1]
RX = [b""]
PINGS = set()
FAULT = [None]
LASTP = [time.ticks_ms()]
POLL = [False]
STOP = [None]
def out(tag, s):
    print("%%d %%s %%s" %% (time.ticks_ms(), tag, s))
def send(verb, args=(), quiet=False):
    SEQ[0] = (SEQ[0] + 1) %% 65536
    if SEQ[0] == 0:
        SEQ[0] = 1
    n = SEQ[0]
    line = ";".join([verb, str(n)] + [str(a) for a in args])
    U.write((line + "\n").encode())
    if quiet:
        PINGS.add(n)
    else:
        out(">", line)
    return n
def pump():
    d = U.read()
    lines = []
    if d:
        RX[0] += d
        while b"\n" in RX[0]:
            raw, RX[0] = RX[0].split(b"\n", 1)
            try:
                s = str(raw.strip(), "utf-8")
            except Exception:
                s = repr(raw)
            if not s:
                continue
            f = s.split(";")
            if f[0] == "ack" and len(f) == 2 and f[1].isdigit() and int(f[1]) in PINGS:
                PINGS.discard(int(f[1]))
                continue
            out("<", s)
            if f[0] == "ev" and len(f) > 1 and f[1] == "FAULT":
                FAULT[0] = s
            lines.append(s)
    if len(PINGS) > 50:
        PINGS.clear()
    return lines
def tick():
    now = time.ticks_ms()
    if POLL[0]:
        if time.ticks_diff(now, LASTP[0]) >= 20:
            send("status", quiet=True)
            LASTP[0] = now
    elif time.ticks_diff(now, LASTP[0]) >= 40:
        send("ping", quiet=True)
        LASTP[0] = now
    return pump()
def wait_for(pred, timeout_ms):
    t0 = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
        for s in tick():
            if pred(s):
                return s
        time.sleep_ms(1)
    return None
def pause(ms):
    wait_for(lambda s: False, ms)
def is_reply(n):
    a = "ack;%%d" %% n
    k = "nak;%%d" %% n
    return lambda s: s == a or s.startswith(a + ";") or s.startswith(k + ";")
def cmd(verb, args=(), timeout_ms=2000):
    n = send(verb, args)
    r = wait_for(is_reply(n), timeout_ms)
    if r is None:
        out("H", "%%s: no reply" %% verb)
    return r
def kv(s, key):
    for part in (s or "").split(";"):
        k, _, v = part.partition("=")
        if k == key:
            return float(v)
    return None
def move(deg):
    FAULT[0] = None
    out("H", "move to %%.3f" %% deg)
    n = send("moveto", ("%%.3f" %% deg,))
    r = wait_for(is_reply(n), 1000)
    if r is None or r.startswith("nak"):
        out("H", "move refused: %%r" %% r)
        return "nak"
    POLL[0] = True
    t0 = time.ticks_ms()
    r = wait_for(lambda s: s.startswith("ev;TARGET;") or s.startswith("ev;FAULT;"), 9000)
    dt = time.ticks_diff(time.ticks_ms(), t0)
    POLL[0] = False
    pause(60)
    st = cmd("status")
    if r is None:
        out("H", "RESULT move %%.3f: neither TARGET nor FAULT in 9 s" %% deg)
        return "timeout"
    if r.startswith("ev;TARGET;"):
        a = kv(r, "angle")
        out("H", "RESULT move %%.3f: TARGET angle %%.3f, short by %%.3f, %%d ms, xactual %%s" %% (
            deg, a, a - deg, dt, kv(st, "xactual")))
        return "target"
    a = kv(st, "angle")
    STOP[0] = a
    out("H", "RESULT move %%.3f: %%s after %%d ms; angle %%s xactual %%s" %% (
        deg, r.split(";", 3)[-1], dt, a, kv(st, "xactual")))
    cmd("faults")
    return "fault"
def recover():
    out("H", "recover")
    pause(1000)
    cmd("status")
    cmd("clrfault")
    cmd("hv", ("on",))
    pause(300)
    t0 = time.ticks_ms()
    FAULT[0] = None
    cmd("home")
    r = wait_for(lambda s: s.startswith("ev;HOMED;") or s.startswith("ev;FAULT;"), 30000)
    out("H", "RESULT recover: %%s %%d ms after home" %% (
        (r or "nothing").split(";")[1] if r else "nothing", time.ticks_diff(time.ticks_ms(), t0)))
    if r and r.startswith("ev;HOMED;"):
        cmd("arm")
        return True
    cmd("status")
    cmd("faults")
    return False
STEPS = %(steps)s
try:
    cmd("clrfault")
    out("H", cmd("id"))
    out("H", cmd("limits"))
    cmd("hv", ("on",))
    pause(300)
    cmd("home")
    r = wait_for(lambda s: s.startswith("ev;HOMED;") or s.startswith("ev;FAULT;"), 30000)
    if not (r and r.startswith("ev;HOMED;")):
        raise Exception("first home: %%r" %% r)
    cmd("arm")
    for step in STEPS:
        if step[0] == "move":
            if move(step[1]) == "fault":
                pass
        elif step[0] == "recover":
            if not recover():
                raise Exception("recovery failed")
        elif step[0] == "pause":
            pause(step[1])
        elif step[0] == "past_stop":
            stop = STOP[0]
            if stop is None:
                raise Exception("past_stop without a stop")
            out("H", "stop taken as %%.3f" %% stop)
            for d in step[1]:
                out("H", "target %%.2f deg beyond the stop" %% d)
                res = move(stop - d)
                if res == "fault":
                    if not recover():
                        raise Exception("recovery failed")
                elif res == "target":
                    pause(500)
                    cmd("status")
                    if move(stop + 10.0) == "fault":
                        if not recover():
                            raise Exception("recovery failed")
    if FAULT[0] is None:
        move(0.0)
    cmd("disarm")
    cmd("hv", ("off",))
    out("H", "sequence complete")
except Exception as e:
    out("H", "ABORT %%r" %% e)
    try:
        send("stop")
        time.sleep_ms(300)
        pump()
        send("disarm")
        time.sleep_ms(200)
        pump()
        send("hv", ("off",))
        time.sleep_ms(300)
        pump()
    except Exception as e2:
        out("H", "shutdown error %%r" %% e2)
finally:
    out("H", "program end")
    U.deinit()
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--board", required=True, choices=sorted(UARTS))
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--steps", help="a Python list of steps instead of a preset")
    ap.add_argument("--pyb", default=(sorted(glob.glob("/dev/serial/by-id/usb-MicroPython_Pyboard*")) or ["/dev/ttyACM2"])[0])
    ap.add_argument("--max-seconds", type=float, default=240.0)
    args = ap.parse_args()
    steps = eval(args.steps) if args.steps else PRESETS[args.preset or "survey"]
    program = PROGRAM % {"uart": UARTS[args.board], "steps": repr(steps)}

    s = serial.Serial(args.pyb, 115200, timeout=0.05)
    s.write(b"\r\x03\x03")
    time.sleep(0.3)
    s.reset_input_buffer()
    s.write(b"\r\x01")
    buf, end = b"", time.time() + 3
    while time.time() < end and b"raw REPL; CTRL-B to exit" not in buf:
        buf += s.read(256)
    if b"raw REPL" not in buf:
        sys.exit("no raw REPL on %s: %r" % (args.pyb, buf[-200:]))
    time.sleep(0.1)
    s.reset_input_buffer()
    print("# stall_probe board=%s uart=%d steps=%r" % (args.board, UARTS[args.board], steps), flush=True)
    print("# host start %s" % time.strftime("%Y-%m-%d %H:%M:%S"), flush=True)
    data = program.encode()
    for i in range(0, len(data), 256):  # in pieces: the raw REPL has no flow control
        s.write(data[i:i + 256])
        s.flush()
        time.sleep(0.01)
    s.write(b"\x04")
    buf, end, done = b"", time.time() + args.max_seconds, False
    while time.time() < end and not done:
        buf += s.read(4096)
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("ascii", "replace").rstrip("\r")
            if text.startswith("OK"):
                text = text[2:]
            if text:
                print(text.replace("\x04", ""), flush=True)
            if "program end" in text or "Traceback" in text or "Error:" in text:
                done = True  # the last two: the program did not start, or died
    time.sleep(0.3)
    tail = (buf + s.read(4096)).replace(b"\x04", b"").decode("ascii", "replace").strip()
    if tail and tail != ">":
        print("# tail: %s" % tail, flush=True)
    print("# host end %s%s" % (time.strftime("%H:%M:%S"), "" if done else " (TIMED OUT)"), flush=True)
    s.write(b"\x02")
    s.close()


if __name__ == "__main__":
    main()
