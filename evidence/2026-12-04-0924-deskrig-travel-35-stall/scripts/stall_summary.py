#!/usr/bin/env python3
"""Reduce stall_probe.py logs: for every move that ended in a FAULT, when and where the lever
stopped (the first `status` sample from which the encoder stays within 0.2 deg of its deepest
reading or comes back from it), when the FAULT came, how far the ramp generator had run past the
lever by then, and whether the rotor dropped back in between (the encoder more than 1 deg off
the stop after contact).

Usage: stall_summary.py <log> [<log> ...]"""
import re, sys

ST = re.compile(r"angle=(-?[\d.]+);xactual=(-?[\d.]+).*?faults=(\d+).*?;t=(\d+)")
for path in sys.argv[1:]:
    move, samples = None, []
    for line in open(path, errors="replace"):
        m = re.search(r" H move to (-?[\d.]+)", line)
        if m:
            move, samples, fault_t = float(m.group(1)), [], None
            continue
        if move is None:
            continue
        m = re.search(r"ev;FAULT;(\d+);(.*)", line)
        if m:
            fault_t, detail = int(m.group(1)), m.group(2).strip()
            continue
        m = ST.search(line)
        if m and " < ack;" in line:
            samples.append((int(m.group(4)), float(m.group(1)), float(m.group(2)), int(m.group(3))))
        m = re.search(r"H RESULT move (-?[\d.]+): (code=\S+)", line)
        if m and fault_t is not None:
            live = [s for s in samples if s[0] < fault_t]
            deepest = min(s[1] for s in live)
            contact = next(s for s in live if s[1] <= deepest + 0.2)
            after = [s for s in live if s[0] >= contact[0]]
            back = max(s[1] for s in after) - deepest
            end = [s for s in samples if s[3] != 0][0]
            print("%-28s to %7.2f: stop %8.3f  FAULT %4d ms after contact, ramp %5.2f deg past the lever"
                  " (xactual %8.3f)%s" % (
                      path.split("/")[-1], move, deepest, (fault_t - contact[0]) / 1000,
                      deepest - end[2], end[2],
                      ", rotor dropped back %.1f deg" % back if back > 1.0 else ""))
            move = None
