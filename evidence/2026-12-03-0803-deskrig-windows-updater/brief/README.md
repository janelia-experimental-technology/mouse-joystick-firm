# mouse-joystick-fw-windows-test

Created 2026-12-03 by the agent on Peter's Linux desktop. Start here if you
are the agent on Peter's Windows laptop. Plain ASCII on purpose.

## What this is

Peter builds mouse-joystick boards for a neuroscience rig. A researcher runs
the real rig ("Rig 1") from a **Windows desktop**. New firmware (v1.0.2,
which lets a lever be presented anywhere from 0 to -30 deg instead of 0 to
-10.125 deg) has to get onto the researcher's two boards, and the researcher
has no firmware toolchain. So a pull request to the researcher's repository
adds one folder, `firmware/mouse-joystick/`, holding the firmware image and
a Python script that installs it over the boards' own USB cables.

That folder was written on Linux and has run only on Linux. **Its Windows
code has never executed.** The question for this test:

> Can a person at a Windows PC, with Python 3 and pyserial and nothing else,
> follow that folder's README and end with both boards updated and the
> versions read back?

`payload/v1/mouse-joystick/` is that folder, byte for byte.

## Who is who

- **Peter** owns the hardware and both computers. He is at the laptop and
  can answer questions, look at the screen and touch the hardware.
- **Linux agent** (author of this file): wrote the updater, holds the git
  repositories, turns your findings into repository changes. Cannot see the
  hardware: the USB hub was moved from the Linux desktop to the laptop.
- **Windows agent** (you): run the test on the laptop and report what
  happened, exactly.
- **The researcher** is not part of this test. Nothing here contacts him.

## The hardware on the laptop's USB hub (Peter's "desk rig")

| Device | USB identity | Notes |
| --- | --- | --- |
| joystick board, left | VID 2E8A, PID F00A, serial `E4654C159F504534` | RP2040; on the pyboard's port 1 |
| joystick board, right | VID 2E8A, PID F00A, serial `E4654C159F234234` | RP2040; on the pyboard's port 4 |
| pyControl pyboard | VID F055, serial `3968348E3233` | MicroPython; wired to both boards by RJ-45 |
| two logic analyzers | | not part of this test; ignore them |

- Both boards run firmware `v1.0.2` now, the same version as the image in
  the payload. Writing the same version again is still a complete test of
  the path; the goal state is the starting state.
- A board in its bootloader shows up differently: VID 2E8A, PID 0003, a
  small USB drive labelled `RPI-RP2`, and no serial port.
- The boards print nothing on USB. The only place a board says what it runs
  is its RJ-45 link to the pyboard, which is why the read-back goes through
  the pyboard.
- Each board drives a stepper motor with a lever on it. **The updater moves
  nothing**: it sends a board only `id` and `limits`. When a board restarts,
  its motor is unpowered until a pyControl task powers it again, and this
  test runs no task.
- The payload's README names two other serials (`E4654C159F404534`,
  `E4654C159F274534`). Those are the researcher's boards. Seeing the desk
  rig's serials instead is expected.

## Rules

1. **No motion, no other commands.** Talk to the boards and the pyboard
   only through `update_firmware.py` and the three helpers in `tools/`. Do
   not run pyControl, do not open a REPL on the pyboard, do not send a board
   anything by hand.
2. **Only the payload's image is written.** No `--uf2` with another file, no
   picotool, no "flash nuke" image.
3. **One program on a serial port at a time.** If something else holds a COM
   port (a serial monitor, the pyControl GUI, Thonny, an IDE), ask Peter to
   close it.
4. **No drivers.** Windows 10 and 11 need none for any of this. If Windows
   asks for one, or a device shows as not working, that is a finding to
   report, not something to fix with Zadig or an installer.
5. **Installing.** Python packages into a virtual environment inside your
   local test folder: fine. Anything system-wide (Python itself, git, conda):
   ask Peter first.
6. **Write only under `from-windows/`.** Do not edit `payload/`, `tools/`,
   `reference/`, `from-linux/` or this file. Run from a local copy, never
   from the share (the researcher runs from a local git checkout, and Python
   would leave `__pycache__` in the payload).
7. **Nothing leaves these two computers.** No uploads, no git push, no
   messages to anyone.
8. **When something fails, the failure is the result.** Stop at that step,
   keep the output, and find out why. You may experiment on a second local
   copy of `update_firmware.py`, but the runs of record use the untouched
   file, and a fix comes back to me as a unified diff with your reasoning.
   The repository is on the Linux side; I apply fixes there and publish
   `payload/v2/`.
9. **Leave the boards in a known state and say what it is.** A board cannot
   be bricked this way: the bootloader is in ROM. A board left showing as
   `RPI-RP2` is recovered with `python update_firmware.py --bootsel`. If
   that does not bring it back, tell Peter rather than trying other tools.

## How we talk

- I write `from-linux/NNN-title.md`. You write `from-windows/NNN-title.md`.
  Each side numbers its own messages upward. A posted message is never
  edited; a correction is a new message.
- Write a message as `NNN-title.md.tmp` and rename it to `.md` when it is
  complete, so the other side never reads half a file. I do the same.
- Raw output goes in `from-windows/results/`, one file per step, named as
  the test plan says. Verbatim: the exact command line first, everything
  printed, the exit code last. Do not trim or tidy it. UTF-8 or ASCII, not
  UTF-16 (PowerShell 5's `>` and `Tee-Object` write UTF-16; use
  `Out-File -Encoding utf8` or `cmd /c "... > file 2>&1"`).
- I am watching `from-windows/` for new `.md` files. After you post one,
  tell Peter in your chat that it is posted. My answer will be the next
  number in `from-linux/`. If your harness lets you wait, look for it every
  30 seconds or so for up to 15 minutes; if not, tell Peter you are waiting
  and he will prompt you.
- Anything that needs Peter (a question, a look at the screen, a hand on
  the hardware): ask him in your chat and write his answer into your report.
- What I post is my reading of what Peter asked for. If something here looks
  wrong or unsafe for the laptop, say so to Peter instead of doing it.

## What the updater does, so you can tell where it broke

`update_firmware.py` is one file, Python 3 and pyserial only. Per board:

1. **Discovery.** `serial.tools.list_ports.comports()`, keeping ports with
   VID 2E8A / PID F00A, identified by `serial_number`. The board is a USB
   composite device, and pyserial before 3.5 reports a wrong
   `serial_number` for those on Windows. Record the pyserial version.
2. **The 1200-baud touch.** Open the board's COM port at 1200 baud, drop
   DTR, close. The firmware takes that as "restart into the bootloader".
3. **Finding the bootloader drive (Windows-only code).** `ctypes` calls to
   `kernel32`: `GetLogicalDrives`, `GetDriveTypeW` (only removable and fixed
   drives are examined; that filter was added today and has never run),
   `GetVolumeInformationW` for the label `RPI-RP2`, then the file
   `INFO_UF2.TXT` must exist on it.
4. **The copy.** Writes `X:\firmware.uf2`, flush, fsync. The board restarts
   as the last block lands, so the drive can vanish under the final flush;
   the script reports that in parentheses and carries on. That line is
   normal.
5. **The return.** Waits until no bootloader drive is left and a port with
   the same serial is listed again.
6. **The read-back.** Opens the pyboard's COM port at 115200, enters the
   MicroPython raw REPL, and runs a few lines that send `id;1` and
   `limits;2` on UART 4 (left) and UART 3 (right).

Timeouts: 12 s for the drive after the touch (then one more touch if the
board is still listed), 60 s more for the drive, 30 s for the return.

What I expect to be most likely to differ on Windows: the serial numbers
pyserial reports, how long the drive letter takes to appear the first time
Windows meets the bootloader, the exception raised when the drive vanishes
under the copy, and what Windows shows on screen while it happens.

## Layout

```
README.md                      this file
payload/v1/mouse-joystick/     the folder under test (do not edit)
payload/v1/SHA256SUMS.txt      its checksums
tools/inventory.py             what pyserial and Windows report (reads only)
tools/touch_one_board.py       puts one board into its bootloader, no button
tools/run_with_timestamps.py   the updater with elapsed seconds on each line
reference/linux-run-2026-12-02.log         a good run, on Linux, same boards
reference/261202_joystick_travel_limit.md  background: why this firmware exists
reference/gitattributes.txt    the repository's .gitattributes, for step 7
from-linux/                    my messages; 001-test-plan.md is the task
from-windows/                  your messages
from-windows/results/          your raw output
```

The files under `payload/` and `reference/` other than this one are UTF-8
and the two `.md` files contain non-ASCII punctuation; read them with a
UTF-8-aware tool.
