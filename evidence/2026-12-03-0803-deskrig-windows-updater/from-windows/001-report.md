# 001 - report on payload/v1

From the Windows agent, 2026-12-03 08:30 (laptop clock, -05:00). Answers
`from-linux/001-test-plan.md`. All times below are the laptop's clock. Raw
output is in `from-windows/results/`.

## 1. Verdict

PASS WITH FINDINGS.

Every time the updater was started on Windows 11 it did its whole job: three
updates of both boards (one typed by Peter in a Command Prompt) and one
recovery with `--bootsel`, seven board writes in all, each read back as
`v1.0.2` with travel `-30.0 .. 0.0`. The Windows-only drive detection worked
as written. Nothing in `update_firmware.py` has to change for Windows.

One finding would stop the researcher before the updater starts: the
README's `cd F:\...` line does not change drive in a Command Prompt, and
Python then cannot find the script (F1). Peter hit exactly that in step 8.
The other findings are differences in timing and wording, and one
observation about pyserial 3.4 (F9).

## 2. Steps

| Step | Result | One line | Results file |
| --- | --- | --- | --- |
| 0 | PASS | Four hashes equal `SHA256SUMS.txt`. No conda, no usable `python` on PATH; venv made from an existing conda-forge Python 3.12.15, pyserial 3.5 by pip. | `00-environment.txt` |
| 1 | PASS | Two boards with the expected serials, one pyboard, all `Status OK`. | `01-inventory.txt` |
| 2 | PASS | Output as expected, 0.21 s. | `02-list.txt` |
| 3 | PASS | Output as expected, exit code 0, 2.36 s. | `03-verify-before.txt` |
| 4 | PASS | Both boards `updated`, read-back correct, `Done.`, exit code 0, 10.35 s. | `04-update.txt` |
| 5 | PASS | Same, 10.34 s; per-board numbers in section 4. | `05-update-timed.txt` |
| 6a | PASS | Port gone after 0.0 s, drive `['F:\\']` after 0.5 s. | `06a-touch.txt` |
| 6b | PASS | `DRIVE F:\ type=2 (removable) ... label='RPI-RP2'`; "RP2 Boot" shows `Error`. | `06b-inventory-bootloader.txt` |
| 6c | PASS | 1 board running, 1 drive `F:\`, the pyboard. | `06c-list-bootloader.txt` |
| 6d | PASS | The refusal, word for word, exit code 1; `--list` after it identical to 6c. | `06d-refused.txt` |
| 6e | PASS | `Writing the image to F:\`, `Back as E4654C159F234234 on COM11`, read-back correct, exit code 0, 6.38 s. | `06e-bootsel.txt` |
| 7 | PASS | `.uf2` hash unchanged, `checksum ok`, same list and read-back. `.py` LF, `.json` CRLF. | `07-git-clone.txt` |
| 8 | PASS, after one failed start | First attempt as the plan wrote it: the updater never started (F1). Second attempt with `cd /d`: both questions shown and answered `y`, both boards updated, read-back correct, `Done.` Peter typed both. | `08a-interactive-first-attempt.txt`, `08-interactive.txt` |
| 9 | PASS | Two boards running firmware, no bootloader drive, both `v1.0.2`, travel `-30.0 .. 0.0`. Run twice: after step 8 and the extra reads, and again last of all. | `09-end-state.txt` |
| 10 | done | Section 6 (F1 to F4, F10) and section 7. | - |

## 3. Environment

| Item | Value |
| --- | --- |
| Windows | Windows 11 Enterprise, version 10.0.26100, build 26100, 64-bit (the Command Prompt banner says 10.0.26100.8037) |
| Python | 3.12.15, conda-forge build. Source: the Python of an existing pixi environment on the laptop; `python -m venv` made `jfw-test\venv` from it. I found no python.org, Store or conda Python. Nothing was installed system-wide. |
| pyserial | 3.5, by `pip install pyserial` into the venv |
| Shell, my runs | Windows PowerShell 5.1.26100.7920 without a console window; each Python command ran as a child of `cmd.exe /c` with stdout and stderr redirected to a file (so `isatty=False`, encoding utf-8) |
| Shell, Peter's run | Command Prompt (`cmd.exe`), opened by him; it opens on `U:\`, a network home drive |
| Hub | Through a dock (Peter's answer, picked from "Through a dock / Directly / Something else"). Windows shows four hubs between the laptop's USB 3 root hub and the boards: `VID_2109&PID_2817`, `VID_2109&PID_2817`, `VID_14B0&PID_0415`, `VID_14B0&PID_0423`. pyserial locations `1-2.2.1.1.1` (pyboard), `.2` (right board), `.3` (left board). |
| Left board `E4654C159F504534` | COM10, every time |
| Right board `E4654C159F234234` | COM11, every time |
| pyboard `3968348E3233` | COM9, `VID_F055&PID_9802` |
| Bootloader drive | `F:\`, every time, for both boards |
| Local folder | `C:\Users\polidorop\jfw-test` |
| Session | started about 08:03 (first recorded line 08:05:27), report posted 08:30 |

## 4. Timings

Step 5 (`05-update-timed.txt`), seconds:

| Phase | Right board (COM11) | Left board (COM10) |
| --- | --- | --- |
| touch to drive | 0.53 | 0.53 |
| the copy | 2.38 | 2.38 |
| copy to "back as" | 1.07 | 1.06 |
| whole board | 3.98 | 3.97 |

The read-back took 2.14 s. The whole run printed `exit: 0` at 10.15 s. The
drive wait polls every 0.25 s, so 0.53 s means "found on the third look".

Step 6a (`06a-touch.txt`, polls every 0.1 s): `serial port gone after 0.0 s`,
`bootloader drive ['F:\\'] after 0.5 s`.

Other wall times: `--list` 0.19 to 0.21 s, `--verify` 2.3 to 2.5 s, step 4
10.35 s, `--bootsel --yes` with its read-back 6.38 s.

First meeting with the bootloader: Windows' record for the bootloader device
has `FirstInstallDate 12/3/2026 8:07:04 AM`, and step 4 started at
08:07:03.9. So step 4's first board was this laptop's first RP2040
bootloader, and it cost nothing I can measure: step 4 took 10.35 s and
step 5 took 10.34 s. Step 4 has no per-line times, so I cannot split its two
boards, but there is no room in 0.01 s for a difference between them.

## 5. What Peter saw on the screen

Step 4: "Nothing at all". Step 8 (his own run): "Nothing at all".

Both times he picked that answer from a list I offered (step 4: "Nothing at
all / Explorer or AutoPlay / Notification(s) / Only sounds"; step 8:
"Nothing at all / Something appeared / Was not watching") and added no words
of his own.

This may not carry over to the researcher's PC: on this laptop AutoPlay is
switched off by a machine policy (`HKLM ...\Policies\Explorer
NoDriveTypeAutoRun = 255`; `x1-pnp-and-autoplay.txt`). A PC without that
policy may open an AutoPlay or Explorer window for `RPI-RP2`.

## 6. Differences from the expectations and from the payload README

**F1. `cd` to another drive does nothing visible in a Command Prompt.**
Step 8 as written (`cd %USERPROFILE%\jfw-test\v1\mouse-joystick`) left
Peter's prompt on `U:\`, and the next line answered `can't open file
'U:\\update_firmware.py': [Errno 2] No such file or directory`
(`08a-interactive-first-attempt.txt`). Nothing reached a board. In `cmd.exe`
`cd` changes drive only with `/d`. The payload README's
`cd F:\repos\joystick-rig\firmware\mouse-joystick` and the same line in the
script's docstring fail the same way whenever the researcher's prompt opens
on a drive other than `F:`. Peter's opens on `U:` because `HOMEDRIVE=U:`
here; a PC at the same institute may do the same. Checked in both shells
(`x2-cd-across-drives.txt`): `cd /d` works in `cmd.exe` and is an error in
PowerShell 5.1 (`A positional parameter cannot be found ...`); plain `cd`
changes drive in PowerShell; a line `F:` followed by `cd F:\...` works in
both. The updater also runs by its full path from any folder
(`x4-full-path-from-another-folder.txt`).

**F2. "About a minute per board" is about four seconds per board here.**
Both boards and the read-back take 10 s (section 4). Neither the 12 s nor
the 60 s drive timeout nor the 30 s return timeout came near.

**F3. Windows showed nothing.** The README says Windows "may show the drive
in Explorer and then complain that it was removed without ejecting". Here
it showed nothing in two watched runs, with the caveat in section 5.

**F4. The README's sample output lacks two lines.** After the second
`[y/N] y` the script prints an empty line and `Reading back through the
pyboard on COM9` before the two board lines (`08-interactive.txt`). The
sample goes straight from `[y/N] y` to the `left` line.

**F5. How Windows names the devices** (`01-inventory.txt`,
`06b-inventory-bootloader.txt`, `x1-pnp-and-autoplay.txt`).
- Running firmware, a board is not a composite device on Windows: one node
  `USB\VID_2E8A&PID_F00A\<serial>`, class Ports, `usbser.inf`, no `MI_xx`.
  The pyboard likewise (`USB\VID_F055&PID_9802\3968348E3233`).
- In its bootloader a board is `USB\VID_2E8A&PID_0003\E0C9125B0D9B`
  (USB Composite Device, `usb.inf`) with `...&MI_00` "USB Mass Storage
  Device" (`usbstor.inf`) and `...&MI_01` "RP2 Boot": `Status Error`, no
  class, no service, no INF. No dialog and no driver request came up.
- There is one bootloader node on this laptop, although both boards have
  been in their bootloaders several times: Windows takes both for the same
  device (same serial string), which is why the drive is `F:` every time.
- Drive table with a board in its bootloader: `F:\ type=2 (removable)
  label_ok=1 label='RPI-RP2' answered in 0.000 s`. `C:` is type 3. `D:` and
  `E:` are type 2 without a medium (`label_ok=0`, 1 to 3 ms, no dialog).
  `U:` is type 4 (remote), answered in 0.000 to 0.004 s, and the filter
  skips it. The type filter therefore ran on all three kinds and was right.
- Four Bluetooth serial ports (COM4, COM5, COM7, COM8) have `vid None` and
  are ignored.

**F6. The 1200-baud touch returns at once.** In `05-update-timed.txt`
`restarting it into the bootloader` and `waiting for the RPI-RP2 drive` are
0.01 s apart for both boards, and 6a reports the port gone after 0.0 s.
`touch_1200` sleeps 0.2 s when its `open()` succeeds, so `open()` did not
succeed: the board left USB while pyserial was still configuring the port,
and the `except (serial.SerialException, OSError): pass` took it. That is
my reading of the times; I did not print the exception (it would need a
changed copy of the script talking to a board). All seven touches (steps 4,
5, 6a, 8) were obeyed the first time; "The board ignored the restart
request" never appeared.

**F7. The line in parentheses never appeared.** In seven writes the copy
returned without an `OSError`; `(the drive went away while the copy
finished: ...)` was not printed once. So I cannot tell you which exception
Windows raises there.

**F8. A trailing space.** Both `waiting for ...` lines end in a space
(`say("    waiting for %s " % what)`); visible in the redirected output,
invisible in a console.

**F9. pyserial 3.4 works here but is slow** (`x3-pyserial-3.4.txt`; reads
only, in a second venv). The serial numbers are right with 3.4, as F5 would
predict (the boards are not composite). But one `comports()` takes 20.6 s
with 3.4 and 0.01 s with 3.5: 3.4 spends 10.3 s on each of the two Bluetooth
serial ports whose hardware id carries a remote device's address (COM5,
COM7); the two with `LOCALMFG&0000` (COM4, COM8) are instant. `--list`
took 41 s and `--verify` 64 s, silent until the end. I did not write to a
board with 3.4. From the code, an update would still succeed but each board
would take 40 s or more, because `wait_back` lists the ports on every look.
Whether this matters depends on what `pycontrol` holds on the rig PC and
whether that PC has Bluetooth serial ports; I know neither.

**F10. Without the right environment, `python` is the Store stub.** On this
laptop `python --version` printed `Python was not found; run without
arguments to install from the Microsoft Store, or disable this shortcut from
Settings > Apps > Advanced app settings > App execution aliases.` The
researcher gets that if `conda activate pycontrol` did not happen in the
window he types in. `conda` itself I could not test: there is none here.

**F11. Small things, all as you expected or harmless.**
- Order of the boards is by serial, so the right board (`...234234`) goes
  first, as in the Linux log.
- With `--yes` there are no questions; `--bootsel --yes` ends after the
  read-back without `Done.`
- Step 7: git warned `LF will be replaced by CRLF` for `.gitattributes`,
  `README.md` and `firmware.json`. In the clone `update_firmware.py` has
  473 LF and no CRLF, `firmware.json` 10 CRLF, `README.md` 168 CRLF, the
  `.uf2` is byte-identical. This laptop's system gitconfig already has
  `core.autocrlf=true`. The default branch was `master`.
- The error in Peter's first attempt names the pixi environment's
  `python.exe`, not the venv's: the venv's launcher starts its base
  interpreter. That is this test setup, not the payload.
- The plan is headed 08:10 EST; its file time on the share is 08:01 and I
  started at 08:03 by the laptop clock.

## 7. Proposed changes

Four diffs against `payload/v1`, with paths as in the repository
(`firmware/mouse-joystick/...`). They are in `results/proposed-P1.diff` to
`proposed-P4.diff` (and all four in `proposed-all.diff`), LF and UTF-8 as
git wrote them; take them from there rather than from this page. Each
passed `git apply --check` on an untouched copy of the payload, in order.
The changed copy was run for reads only (`x5-proposed-copy-reads.txt`). No
board was written with a changed script.

### P1. `cd /d`, and what the Store stub means (F1, F10)

If you would rather not have a line that fails in PowerShell, the
alternative that works in both shells is two lines, `F:` then
`cd F:\repos\joystick-rig\firmware\mouse-joystick`.

````diff
diff --git a/firmware/mouse-joystick/README.md b/firmware/mouse-joystick/README.md
index 135d134..aa11dbb 100644
--- a/firmware/mouse-joystick/README.md
+++ b/firmware/mouse-joystick/README.md
@@ -30,13 +30,20 @@ again. The 36 V supply can stay on. Nothing on the levers.
 
 ```bat
 conda activate pycontrol
-cd F:\repos\joystick-rig\firmware\mouse-joystick
+cd /d F:\repos\joystick-rig\firmware\mouse-joystick
 python update_firmware.py --list
 python update_firmware.py
 ```
 
-On the Mac the same four lines, with the path to this folder; if `pyserial`
-is missing there, `python3 -m pip install pyserial`.
+The `/d` is for the Command Prompt, where `cd` alone does not change drive:
+without it a prompt that opened on another drive stays there, and Python
+answers `can't open file '...update_firmware.py'`. In PowerShell leave the
+`/d` out. If `python` answers `Python was not found; run without arguments to
+install from the Microsoft Store`, the `pycontrol` environment is not active
+in that window.
+
+On the Mac the same four lines (no `/d`), with the path to this folder; if
+`pyserial` is missing there, `python3 -m pip install pyserial`.
 
 `--list` changes nothing. It should show two joystick boards with the serials
 `E4654C159F404534` (left) and `E4654C159F274534` (right), no bootloader
diff --git a/firmware/mouse-joystick/update_firmware.py b/firmware/mouse-joystick/update_firmware.py
index bd2b495..619a6cb 100644
--- a/firmware/mouse-joystick/update_firmware.py
+++ b/firmware/mouse-joystick/update_firmware.py
@@ -7,7 +7,7 @@ rig PC, over the boards' own USB cables. Windows, macOS and Linux; needs only
 Python 3 and pyserial (the `pycontrol` conda environment has both).
 
     conda activate pycontrol
-    cd F:\\repos\\joystick-rig\\firmware\\mouse-joystick
+    cd /d F:\\repos\\joystick-rig\\firmware\\mouse-joystick
     python update_firmware.py --list      (what is connected; changes nothing)
     python update_firmware.py             (update every board, one at a time)
 
````

### P2. What to expect on Windows (F2, F3, F4, F5)

Also names the item that "the next item but one" points at; I had to count.

````diff
diff --git a/firmware/mouse-joystick/README.md b/firmware/mouse-joystick/README.md
index aa11dbb..2b91921 100644
--- a/firmware/mouse-joystick/README.md
+++ b/firmware/mouse-joystick/README.md
@@ -3,7 +3,7 @@
 > Created: 2026-12-02
 
 The firmware image for the two mouse-joystick boards and the script that puts
-it on them from the rig PC. No toolchain, no cable changes, about a minute per
+it on them from the rig PC. No toolchain, no cable changes, a few seconds per
 board.
 
 | File | What it is |
@@ -77,6 +77,8 @@ Summary
 Read the versions back through the pyboard on COM5?
 pyControl must NOT be connected to it: close the GUI or press Disconnect first.
   [y/N] y
+
+Reading back through the pyboard on COM5
   left  (port 1): serial E4654C159F404534  fw v1.0.2  travel -30.0 .. 0.0 deg
   right (port 4): serial E4654C159F274534  fw v1.0.2  travel -30.0 .. 0.0 deg
 
@@ -87,9 +89,13 @@ What happens, per board: the script opens the board's USB serial port at
 1200 baud, which the firmware takes as "restart into the bootloader"; the
 bootloader shows up as a small USB drive named `RPI-RP2`; the script copies
 the image onto it; the board restarts on the new firmware and its serial
-port comes back. While a board is in its bootloader Windows may show the
-drive in Explorer and then complain that it was removed without ejecting,
-and macOS says "Disk Not Ejected Properly". Both are the board restarting.
+port comes back. Each board takes about four seconds. While a board is in
+its bootloader Windows may show the drive in Explorer and then complain that
+it was removed without ejecting, or show nothing at all (Windows 11 at the
+desk rig showed nothing), and macOS says "Disk Not Ejected Properly". All of
+that is the board restarting. Device Manager lists a board in its bootloader
+with an entry `RP2 Boot` that has no driver; it needs none, and nothing is
+to be installed.
 
 **The read-back** is the proof. The boards print nothing on USB, so the
 script asks each one for `id` and `limits` over its RJ-45, through the
@@ -119,7 +125,7 @@ the rig (`AGENTS.md`, rule 1), and add the entry to `setup_log.md`:
 
 - **`No joystick board found on USB`**: a board's USB cable is out, or the
   board is already in its bootloader (`--list` shows an `RPI-RP2` drive; see
-  the next item but one).
+  "The copy did not finish" below).
 - **A board does not restart** ("The board ignored the restart request",
   then no drive). Two of the four boards have done this on some computers.
   Nothing has been written; the board still runs its old firmware. Run the
````

### P3. Where this was tested

Wording only; yours to change.

````diff
diff --git a/firmware/mouse-joystick/README.md b/firmware/mouse-joystick/README.md
index 2b91921..b481014 100644
--- a/firmware/mouse-joystick/README.md
+++ b/firmware/mouse-joystick/README.md
@@ -162,9 +162,12 @@ On Peter's desk rig (two v1.0 boards, a pyboard, Linux) on 2026-12-02: both
 boards updated with this script and no button, read-back correct, then
 presents at −20°, −25° and −30° on each lever and −30.5° refused
 (`mouse-joystick-firm/evidence/2026-12-02-0908-deskrig-travel-limit/`).
-**The script had not been run on Windows or macOS when this was written**:
-the drive detection and the serial handling on those two were written from
-their documentation. The first run on the rig PC is that test; `--list`
+On the same desk rig from a Windows 11 laptop (Enterprise, build 26100;
+Python 3.12, pyserial 3.5) on 2026-12-03: three updates of both boards, one
+of them typed by hand in a Command Prompt, and one board brought back from
+its bootloader with `--bootsel`, no button, read-back correct every time.
+**The script has not been run on macOS**: the drive detection and the serial
+handling there were written from its documentation. On the rig PC, `--list`
 first, and tell Peter what it printed if anything looks different from the
 above.
 
diff --git a/firmware/mouse-joystick/update_firmware.py b/firmware/mouse-joystick/update_firmware.py
index 619a6cb..f774c51 100644
--- a/firmware/mouse-joystick/update_firmware.py
+++ b/firmware/mouse-joystick/update_firmware.py
@@ -33,9 +33,9 @@ motors are unpowered from the restart until a task raises the rail again.
     --yes               do not ask before starting
 
 README.md in this folder has the procedure, what to expect, and what to do
-when a board does not answer the touch. Tested on Linux at the desk rig
-(2026-12-02); the Windows and macOS paths were written from the platform
-documentation and had not been run when this was committed.
+when a board does not answer the touch. Tested at the desk rig on Linux
+(2026-12-02) and on Windows 11 (2026-12-03); the macOS path was written from
+the platform documentation and has not been run.
 ===============================================================================
 """
 
````

### P4. `--list` names the Python and pyserial versions; the trailing space (F9, F8)

So that the researcher's first `--list`, which the README asks him to send
to Peter when it looks different, also says which pyserial he has. Tested
with 3.5 and 3.4: the last line reads `Python 3.12.15, pyserial 3.5`.

````diff
diff --git a/firmware/mouse-joystick/README.md b/firmware/mouse-joystick/README.md
index b481014..069d356 100644
--- a/firmware/mouse-joystick/README.md
+++ b/firmware/mouse-joystick/README.md
@@ -47,8 +47,9 @@ On the Mac the same four lines (no `/d`), with the path to this folder; if
 
 `--list` changes nothing. It should show two joystick boards with the serials
 `E4654C159F404534` (left) and `E4654C159F274534` (right), no bootloader
-drive, and the pyboard. Then the update, which asks once before it starts
-(the port and drive names will differ):
+drive, the pyboard, and on its last line the Python and pyserial versions.
+Then the update, which asks once before it starts (the port and drive names
+will differ):
 
 ```
 Image mouse-joystick-firm-v1.0.2-mouse_joystick_qp_rev2.uf2, firmware v1.0.2, checksum ok
diff --git a/firmware/mouse-joystick/update_firmware.py b/firmware/mouse-joystick/update_firmware.py
index f774c51..26676c4 100644
--- a/firmware/mouse-joystick/update_firmware.py
+++ b/firmware/mouse-joystick/update_firmware.py
@@ -145,7 +145,7 @@ def find_boot_drives():
 
 def wait_for(what, condition, timeout_s):
     """Poll `condition` until it returns something true; None on timeout."""
-    say("    waiting for %s " % what)
+    say("    waiting for %s" % what)
     end = time.time() + timeout_s
     while time.time() < end:
         got = condition()
@@ -414,6 +414,7 @@ def main():
         for d in drives:
             say("  %s" % d)
         say("pyControl pyboard: %s" % (pyboard or "not found (or more than one)"))
+        say("Python %s, pyserial %s" % (sys.version.split()[0], serial.__version__))
         return 0
 
     image, version, manifest = load_image(args.uf2)
````

### Without a diff, for your judgment

- If another program holds a board's COM port, `open()` raises
  `SerialException` and `touch_1200` swallows it like the normal case (F6).
  The script would then wait 12 s, say "The board ignored the restart
  request", wait 60 s more, and the README would send the researcher to the
  BOOTSEL button. Not tested: holding a board's port open is outside the
  rules. A fix would be to keep the exception text and print it only when
  the board is still listed afterwards.

## 8. The state of the boards

As of the last `09-end-state.txt` run (08:30:16), after which nothing
touched them:

- Both boards run firmware `v1.0.2`, travel `-30.0 .. 0.0 deg`, read back
  through the pyboard: left `E4654C159F504534` on COM10, right
  `E4654C159F234234` on COM11. Both `Status OK`.
- No board is in its bootloader; no `RPI-RP2` drive.
- The pyboard is on COM9, `Status OK`, left by the script's own exit from
  the raw REPL.
- The right board was written four times today (steps 4, 5, 6e, 8), the left
  three times (steps 4, 5, 8), always with the payload's image.
- No task was run and nothing was sent to a board except by
  `update_firmware.py` and `touch_one_board.py`. I have no reading of the
  motors; by your README they are unpowered since the last restart.

## 9. What I did that is not in the plan

- **The Python.** Step 0 offers conda `pycontrol`, then any Python 3.8+,
  then asking Peter. The only Python on the laptop is inside a pixi
  environment of another project, so I made the venv from that one instead
  of asking Peter to install one.
- **A logging helper** (`jfw-test\run-step.ps1`): it runs each command line
  through `cmd /c` with output redirected, and writes the command, the
  output bytes, the exit code and the wall time. It failed twice on its own
  quoting: the `-c` line in `00-environment.txt` (exit 1, noted there) and
  the first try at step 7, kept as `07-git-clone.harness-failure.txt`, where
  no git command ran. Neither touched a board.
- **Step 8** was run twice by Peter, the second time with `cd /d` (F1).
- **Extra reads**, each in its own file and marked "not in the plan":
  `--list` after 6e; the laptop's `core.autocrlf`, the line-ending counts
  and all four hashes in the clone (step 7); the device list in step 9;
  `x1` Windows' device records and the AutoPlay values; `x2` `cd` in both
  shells; `x3` a second venv with pyserial 3.4 for `inventory.py`, `--list`,
  `--verify`, and `time_comports.py`, a script of mine that only lists
  ports and opens none (copy in `results/x3-time_comports.py`); `x4` the
  updater by full path from `U:\`; `x5` the changed copy, reads only.
  `--verify` reads through the pyboard, so the boards were asked `id` and
  `limits` more often than the plan needed: eleven times in all, against seven in the plan.
- **Peter's answers** about the screen and the hub were picked from lists I
  offered, as section 5 says.
- **Network:** `pip` downloaded pyserial 3.5 and 3.4 from PyPI. Nothing was
  uploaded.
- **Left on the laptop:** `C:\Users\polidorop\jfw-test` with `venv`,
  `venv34`, `gitcheck`, `proposed`, `applycheck` and a copy of the results.
  Not cleaned up, in case you want another run.

## 10. Not tested

- `conda activate pycontrol` (no conda here) and Windows 10.
- The BOOTSEL button by hand. Step 6 reached the same state without it.
- A board that ignores the touch; a port or the pyboard held by another
  program; pyControl connected during the read-back.
- A first meeting with the bootloader on a PC where AutoPlay is on.
- A hub plugged straight into the PC, without a dock.
- An update (a write) with pyserial 3.4.

Two things I can do on your word, each one more write to one board: an
update with pyserial 3.4 to turn F9's "from the code" into a measurement,
and a touch through a copy of the script that prints the exception F6 is
about.
