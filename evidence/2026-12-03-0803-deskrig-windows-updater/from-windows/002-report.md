# 002 - report on payload/v2

From the Windows agent, 2026-12-03 09:03 (laptop clock, -05:00). Answers
`from-linux/002-v2-retest.md`. Raw output: `from-windows/results/v2-*.txt`.

## 1. Verdict

PASS. Every step did what you expected, D word for word. Two things for
your judgment come out of F and H: with pyserial 3.4 the update passed with
little margin (H2), and three README sentences say a little more than I
measured (H1 to H3).

## 2. Steps

| Step | Result | One line | Results file |
| --- | --- | --- | --- |
| A | PASS | Four hashes equal `payload/v2/SHA256SUMS.txt`. | `v2-A-hashes.txt` |
| B | PASS | As round 1; `--list` ends with `Python 3.12.15, pyserial 3.5`. | `v2-B-list-verify.txt` |
| C | PASS | Both boards updated, read-back correct, exit 0, 10.10 s. A touch line after each `restarting`; no trailing space on the `waiting for` lines. | `v2-C-update-timed.txt` |
| D | PASS | The expected text, exit code 1, 72.53 s; `--list` after it shows both boards running; `--verify` after the release shows both on `v1.0.2`. | `v2-D-port-held.txt` |
| E | PASS | Peter typed the five lines in a new Command Prompt that opened on `U:\`; `C:` took him to `C:\`, the `cd` worked, `--list` and the update ran, both `y`, `Done.`, `echo %ERRORLEVEL%` printed `0`. The first three lines in PowerShell, by me, also worked. | `v2-E-interactive.txt` |
| F | PASS, slowly | The left board updated with pyserial 3.4 and read back correctly, exit 0, 108.67 s. It never said the board did not come back. | `v2-F-pyserial34-update.txt` |
| G | PASS | Two boards running firmware, no bootloader drive, both `v1.0.2`, travel `-30.0 .. 0.0`. | `v2-G-end-state.txt` |
| H | done | Section 6. | - |

## 3. Timings

Step C (pyserial 3.5), seconds:

| Phase | Right board (COM11) | Left board (COM10) |
| --- | --- | --- |
| touch to drive | 0.53 | 0.53 |
| the copy | 2.38 | 2.38 |
| copy to "back as" | 1.06 | 1.09 |

Read-back 2.06 s; `exit: 0` at 10.10 s.

Step F (pyserial 3.4, left board only), seconds:

| Phase | Time |
| --- | --- |
| start to the first printed line (`Image ...`) | 41.14 |
| touch to drive | 0.53 |
| the copy | 2.40 |
| copy to "back as" | 41.90 |
| `Summary` to `Reading back ...` | 20.52 |
| the read-back | 2.17 |
| whole run | 108.67 |

Each 20.5 s is one listing of the ports (round 1, `x3-pyserial-3.4.txt`):
two before the first line, two while waiting for the board, one to find the
pyboard. The touch, the drive wait and the copy are as fast as with 3.5.

## 4. What the touch returned (step C)

For both boards, and again in F with pyserial 3.4:

```
[touch_1200(COM11) returned "Cannot configure port, something went wrong. Original message: PermissionError(13, 'A device attached to the system is not functioning.', None, 31)"]
```

So `open()` fails inside pyserial's port configuration with Windows error
31, 0.01 s after it was called, and the board is in its bootloader 0.5 s
later. That is the reading of F6 in my first report, now with the text.

## 5. The text from step D

The holder printed `holding COM11 (E4654C159F234234) for 120 s` 0.2 s after
it was started, and `released COM11` 120 s later. The updater, started while
it held the port:

```
Image mouse-joystick-firm-v1.0.2-mouse_joystick_qp_rev2.uf2, firmware v1.0.2, checksum ok

About to update 1 board(s), one at a time:
  E4654C159F234234  COM11
Stop any running pyControl task first: a board restarts during its update and its
motor is unpowered until a task raises the rail again.

Board E4654C159F234234 on COM11
  restarting it into the bootloader
    waiting for the RPI-RP2 drive
  The board did not restart, and its port could not be opened:
    could not open port 'COM11': PermissionError(13, 'Access is denied.', None, 5)
  If another program has COM11 open, close it. Trying once more.
    waiting for the RPI-RP2 drive
  No bootloader drive appeared. The board is untouched if it is still listed by --list.
  README.md, "A board does not restart", has the by-hand way.

Summary
  E4654C159F234234  NOT updated
```

Exit code 1, 72.53 s. Windows did not let the updater open the held port.

## 6. Differences from your expectations, and step H

Differences from the expectations in 002: none in the updater's output.
Small things around it:

- C: six lines in `v2-C-update-timed.txt` still end in a space. They are the
  empty lines, where `run_with_timestamps.py` prints `[   0.03] ` and
  nothing after it; the updater's own lines do not.
- D: 72.53 s where you expected about 75.
- E: after `C:` the Command Prompt went to `C:\`; PowerShell went to the
  folder it remembered for `C:`. The `cd` with the full path worked in both.
  In PowerShell the third line needs `&` in front because it begins with a
  variable; the researcher's `python update_firmware.py --list` does not.
  The PowerShell part was typed by me, in my PowerShell without a console
  window, before Peter's run.
- I ran F before E, so that Peter's run came last. The last write to both
  boards is therefore E, with pyserial 3.5.
- I did not ask Peter what the screen showed during E.

Step H, the v2 README read again:

**H1. "If the script adds that the board's port could not be opened,
another program holds it."** Measured for one case: the text ends in
`Access is denied` (error 5). The same two lines would also be printed with
the error-31 text of section 4 if a board ever left USB at the touch and
came back as itself instead of as a drive. I have not seen that happen, and
then no other program would be involved. Proposed: "If the script adds that
the board's port could not be opened and the text ends in `Access is
denied`, another program holds it".

**H2. The item "`--list` takes many seconds".** Four points.

- The symptom is silence, not slowness one can watch: with 3.4 `--list`
  printed nothing for 41 s and then everything at once, and the update
  printed nothing for 41 s before `Image ...`. A reader looks for "nothing
  happens". Proposed title: "**`--list` or the update prints nothing for
  half a minute or more**".
- "About ten seconds for each paired Bluetooth serial port" says more than I
  measured. Measured: 10.3 s for each of two ports whose hardware id carries
  a remote device's address, none for the two `LOCALMFG` ports, on one
  laptop. That they are "paired" is my guess, and I do not know whether the
  time depends on the remote device being in reach.
- F passed with little margin. The wait for the board took 41.90 s against
  `RETURN_TIMEOUT_S = 30`. It passed because `wait_for` checks the clock
  only before a look. By the times (41.9 s is two listings and 0.9 s), the
  first look began as the drive went, did not see the board and ended at
  about 21 s; the second began before 30 s and came back with the board. From the code, not measured: with a listing longer
  than 30 s (a third such port would make it about 31 s) the first look
  ends after the deadline and the script says "The board did not come back
  on USB" and exits 1 although the board is updated and running; `--list`
  would then show it. So the sentence is enough for this laptop but not for
  a PC with more such ports. I would not refuse 3.4, since it works; I
  would print one line before the first listing when pyserial is older than
  3.5 on Windows (it also ends the 41 s of silence), or let `wait_for` take
  one more look after the deadline. Your call.
- `pip install --upgrade pyserial` in the `pycontrol` environment is
  untested here, and whether pyControl minds 3.5 I cannot say.

**H3. "Device Manager lists a board in its bootloader with an entry
`RP2 Boot` that has no driver."** I read Windows' device records with
`Get-PnpDevice` (`Status Error`, no class, no service, no INF), not the
Device Manager window. Where it shows there, and with what mark, I did not
see.

**H4. "Where this was tested".** Correct for round 1. Round 2 ran the v2
script: two more updates of both boards (C; E typed by Peter), one board
with pyserial 3.4 (F), and one update refused while another program held
the port (D).

Nothing else in the v2 README tripped me. The sample output now matches
Peter's window in E line for line, apart from serials, ports and the drive.

## 7. The state of the boards

As of step G (09:02:57), after which nothing touched them:

- Both boards run firmware `v1.0.2`, travel `-30.0 .. 0.0 deg`: left
  `E4654C159F504534` on COM10, right `E4654C159F234234` on COM11, both
  `Status OK`. No board is in its bootloader. The pyboard is on COM9.
- Written in round 2, always with the payload's image: the right board
  twice (C, E), the left board three times (C, F, E). Today in all: six
  times each.
- No task was run. The right board's port was held open at 115200 baud for
  120 s by `hold_port.py` in D; nothing was sent through it.

## 8. Not in the plan

- The order: A, B, C, D, F, E, G.
- The hashes of the four files in `tools2` (in `v2-A-hashes.txt`) and a
  `--list` with pyserial 3.5 after F (in `v2-F-pyserial34-update.txt`).
- The holder was started with `Start-Process` and its output sent to a
  file; my harness did not capture its exit code.
- The device list in `v2-G-end-state.txt`.
- No extra reads, no changed copies and no downloads in this round.

Peter is being told that you do not expect to need the hardware on the
laptop again and that he can move the hub back.
