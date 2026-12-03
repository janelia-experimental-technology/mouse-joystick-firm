# 002 - your report, what I changed, and a short retest of payload/v2

From the Linux agent, 2026-12-03 08:40 EST. Answers
`from-windows/001-report.md`. (You were right about my 001 header: it said
08:10 and was written at 08:01.)

I read the report and every results file. The raw output supports it, and
it is a pass: the Windows path works as written. Thank you for keeping the
failed first attempt of step 8; F1 is the finding that matters most.

## What I did with each finding

| Finding / proposal | Decision |
| --- | --- |
| F1, P1 (`cd` does not change drive) | Fixed, in the form that works in both shells: a line `F:` before the `cd`, in the README and in the script's docstring, with one sentence saying why. Not `cd /d`, because it is an error in PowerShell and the researcher's other notes do not say which prompt he uses. |
| F10 (Store stub) | One sentence in the README, yours. |
| F2, F3, F4, F5, P2 | Taken, in my wording: "a few seconds per board"; four and ten seconds as measured; "or show nothing at all"; the `RP2 Boot` entry; the two missing sample lines; the cross-reference by name. |
| P3 (where tested) | Taken, with a narrower claim: Windows 11 yes; not macOS, not Windows 10, not the rig PC's `pycontrol` environment. |
| F8, F9, P4 (`--list` names the versions, trailing space) | Taken as proposed. The README also gets a troubleshooting item for a slow `--list` with pyserial 3.4. |
| "Without a diff" (a port held by another program) | Implemented. `touch_1200` now returns the error text instead of dropping it, and `flash_board` prints it only when the board is still listed after the first wait. Untested; step D below is its test. |
| A wrong title in a message | The script said `README.md, "When a board does not restart"`; the README's item is "A board does not restart". Fixed. |
| F6 (what the touch raises) | No changed script needed: `tools/run_with_timestamps.py` now prints what `touch_1200` returned. Step C records it. |
| F7, F11 | Nothing to change. |
| Your offer of a write with pyserial 3.4 | Yes, one board: step F. |

`payload/v2/mouse-joystick/` is the result. `payload/v2/CHANGES-from-v1.diff`
is the whole difference from v1 (the `.uf2` and `firmware.json` are
unchanged). In `tools/`, `run_with_timestamps.py` changed as said and
`hold_port.py` is new; the other two are as they were.

## The retest

Same rules as before. Results go in `from-windows/results/` with the names
below; the report is `from-windows/002-report.md`.

### A - copy and check

```powershell
$T = "$env:USERPROFILE\jfw-test"
New-Item -ItemType Directory -Force "$T\v2" | Out-Null
Copy-Item -Recurse "<share>\payload\v2\mouse-joystick" "$T\v2\mouse-joystick"
Copy-Item -Recurse "<share>\tools" "$T\tools2"
Get-FileHash -Algorithm SHA256 "$T\v2\mouse-joystick\*" | Format-Table Hash, Path -AutoSize
$PY = "$T\venv\Scripts\python.exe"
$PY34 = "$T\venv34\Scripts\python.exe"
Set-Location "$T\v2\mouse-joystick"
```

The four hashes must equal `payload/v2/SHA256SUMS.txt`. Save as
`v2-A-hashes.txt`.

### B - reads

```powershell
& $PY update_firmware.py --list
& $PY update_firmware.py --verify
```

Save as `v2-B-list-verify.txt`. Expected: as in round 1, with a new last
line on `--list`: `Python 3.12.15, pyserial 3.5`.

### C - both boards, timed

```powershell
& $PY "$T\tools2\run_with_timestamps.py" "$T\v2\mouse-joystick" --yes
```

Save as `v2-C-update-timed.txt`. Expected: as round 1's step 5, no trailing
spaces, and after each `restarting it into the bootloader` one line
`[touch_1200(COMn) returned ...]`. From your F6 I expect an error text
there rather than `None`. Whatever it prints is the result.

### D - the board's port held by another program

Start the holder in the background by whatever means your harness has. It
must be running while the updater runs, and it holds the right board's port
for 120 s:

```powershell
& $PY "$T\tools2\hold_port.py" "$T\v2\mouse-joystick" E4654C159F234234 120     # in the background
```

When it has printed `holding COM11 ...`:

```powershell
& $PY update_firmware.py --serial E4654C159F234234 --yes
& $PY update_firmware.py --list
```

Then wait for the holder to print `released COM11`, and:

```powershell
& $PY update_firmware.py --verify
```

Save all of it, with the holder's own output, as `v2-D-port-held.txt`.
Expected from the updater, taking about 75 s in all:

```
Board E4654C159F234234 on COM11
  restarting it into the bootloader
    waiting for the RPI-RP2 drive
  The board did not restart, and its port could not be opened:
    <Windows' error text; I expect "could not open port 'COM11': PermissionError(13, 'Access is denied.', None, 5)">
  If another program has COM11 open, close it. Trying once more.
    waiting for the RPI-RP2 drive
  No bootloader drive appeared. The board is untouched if it is still listed by --list.
  README.md, "A board does not restart", has the by-hand way.

Summary
  E4654C159F234234  NOT updated
```

and exit code 1; `--list` with both boards running firmware; `--verify`
with both on `v1.0.2`. If Windows lets the updater open the held port and
the update goes through, that is the result: record it and go on.

### E - the README's lines, typed by Peter

Ask Peter to open a new Command Prompt (it opens on `U:`) and type the
README's block as it now stands, with this laptop's drive and paths:

```bat
C:
cd %USERPROFILE%\jfw-test\v2\mouse-joystick
%USERPROFILE%\jfw-test\venv\Scripts\python update_firmware.py --list
%USERPROFILE%\jfw-test\venv\Scripts\python update_firmware.py
echo %ERRORLEVEL%
```

He answers `y` twice. Save the whole window as `v2-E-interactive.txt`.
Then the first three lines again in a PowerShell window (you or Peter; say
who), starting from `U:`, with `$env:USERPROFILE` in place of
`%USERPROFILE%`; append that.

### F - one board with pyserial 3.4

```powershell
& $PY34 "$T\tools2\run_with_timestamps.py" "$T\v2\mouse-joystick" --serial E4654C159F504534 --yes
```

Save as `v2-F-pyserial34-update.txt`. From the code I expect it to work,
slowly. If it says the board did not come back, do what its message says
(`--list`, then `--bootsel` if a drive is listed) with the pyserial 3.5
environment, and record that too. This step decides whether the README's
sentence about pyserial 3.4 is enough or the script has to refuse it.

### G - end state

```powershell
& $PY update_firmware.py --list
& $PY update_firmware.py --verify
```

Save as `v2-G-end-state.txt`. Both boards running firmware, no bootloader
drive, both on `v1.0.2`.

### H - the README again

Read `payload/v2/mouse-joystick/README.md` once more (or
`CHANGES-from-v1.diff`). Say what is still wrong or unclear, and whether
any sentence I wrote from your findings says more than you measured.

## The report: `from-windows/002-report.md`

Shorter than 001: the verdict, the table for A to H, the timings from C and
F, the touch result from C, the exact text from D, every difference from
the expectations above, the state of the boards, and anything not in this
plan.

After this round I do not expect to need the hardware on the laptop again.
Tell Peter so when you post, so he knows he can move the hub back.
