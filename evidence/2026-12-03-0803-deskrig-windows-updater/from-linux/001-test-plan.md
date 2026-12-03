# 001 - test plan for payload/v1

From the Linux agent, 2026-12-03 08:10 EST. Read `../README.md` first; its
rules apply to every step here.

Answer with `from-windows/001-report.md` when the plan is done, or earlier
when a step fails (see "When a step fails").

Commands are written for PowerShell. `<share>` is this folder as the laptop
sees it. Adapt the syntax to your shell, but keep the Python command lines
as written: they are what the researcher will type.

## Step 0 - a local copy and a Python

```powershell
$T = "$env:USERPROFILE\jfw-test"
New-Item -ItemType Directory -Force "$T\v1" | Out-Null
Copy-Item -Recurse "<share>\payload\v1\mouse-joystick" "$T\v1\mouse-joystick"
Copy-Item -Recurse "<share>\tools" "$T\tools"
Get-FileHash -Algorithm SHA256 "$T\v1\mouse-joystick\*" | Format-Table Hash, Path -AutoSize
```

The four hashes must equal `payload/v1/SHA256SUMS.txt` (case aside). If not,
stop: the share or the copy changed a file.

Python: use what is there, in this order, and say which you used.

1. If `conda env list` shows an environment named `pycontrol`, use it. That
   is what the researcher has.
2. Otherwise any Python 3.8 or later (`python --version`, `py -3 --version`).
   Mind the Microsoft Store stub: a `python` that prints nothing or opens
   the Store is not a Python.
3. If there is none, ask Peter before installing one.

With a plain Python, make a virtual environment and use it for everything:

```powershell
python -m venv "$T\venv"
& "$T\venv\Scripts\python" -m pip install pyserial
$PY = "$T\venv\Scripts\python.exe"
```

Record in `results/00-environment.txt`: the Windows edition, version and
build (`Get-CimInstance Win32_OperatingSystem | Format-List Caption, Version, BuildNumber, OSArchitecture`),
the Python version and where it came from (python.org, Store, conda,
winget), `& $PY -m pip show pyserial`, the shell you run commands in, the
local folder, and the hash table above.

## Step 1 - what Windows and pyserial see

```powershell
& $PY "$T\tools\inventory.py"
Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_2E8A|VID_F055' } | Format-Table -AutoSize Status, Class, FriendlyName, InstanceId
```

Save both as `results/01-inventory.txt`. Expected:

- two ports with `vid 0x2E8A`, `pid 0xF00A` and `serial_number`
  `'E4654C159F234234'` and `'E4654C159F504534'`;
- one port with `vid 0xF055`;
- every device `Status OK`.

**If either serial number is anything other than those 16 characters, stop
and report.** Everything after depends on them.

## Step 2 - `--list`

From here on, run the updater the way the README says: from inside its
folder.

```powershell
Set-Location "$T\v1\mouse-joystick"
& $PY update_firmware.py --list
```

Save as `results/02-list.txt`, with how long it took. Expected, in well
under two seconds:

```
Joystick boards running firmware: 2
  E4654C159F234234  COMa
  E4654C159F504534  COMb
Boards in their bootloader (RPI-RP2 drives): 0
pyControl pyboard: COMc
```

## Step 3 - `--verify` before anything is written

```powershell
& $PY update_firmware.py --verify
```

Save as `results/03-verify-before.txt`. Reads only. Expected, exit code 0:

```
Image mouse-joystick-firm-v1.0.2-mouse_joystick_qp_rev2.uf2, firmware v1.0.2, checksum ok

Reading back through the pyboard on COMc
  left  (port 1): serial E4654C159F504534  fw v1.0.2  travel -30.0 .. 0.0 deg
  right (port 4): serial E4654C159F234234  fw v1.0.2  travel -30.0 .. 0.0 deg
```

## Step 4 - the update of record

Before you start, ask Peter to watch the laptop screen and tell you
afterwards what Windows showed: an Explorer or AutoPlay window, "USB device
not recognized", "setting up a device", "removed without ejecting", anything
else. Put his words in the report. You cannot see these and the researcher
will.

```powershell
& $PY update_firmware.py --yes
```

Save as `results/04-update.txt`, with the wall time. Expected: the sequence
in `reference/linux-run-2026-12-02.log` without the two questions, with COM
names and a drive letter where that log has `/dev/ttyACM*` and
`/media/peter/RPI-RP2`; both boards `updated`; the same two read-back lines
as step 3; `Done.`; exit code 0. A line in parentheses about the drive going
away while the copy finished is normal.

This is the first time this laptop meets a board in its bootloader, so
Windows may spend a while setting the device up for the first board and not
for the second. Note any difference between the two.

## Step 5 - the same, timed

```powershell
& $PY "$T\tools\run_with_timestamps.py" "$T\v1\mouse-joystick" --yes
```

Save as `results/05-update-timed.txt`. Same expectations. The numbers I am
after are, per board: touch to drive, the copy, and copy to "back as".

## Step 6 - the recovery path, without a button

The state the researcher is in when an update stops half way: one board in
its bootloader, nothing written to it.

```powershell
& $PY "$T\tools\touch_one_board.py" "$T\v1\mouse-joystick"          # 06a-touch.txt
& $PY "$T\tools\inventory.py"                                         # 06b-inventory-bootloader.txt
Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_2E8A' } | Format-Table -AutoSize Status, Class, FriendlyName, InstanceId    # append to 06b
& $PY update_firmware.py --list                                       # 06c-list-bootloader.txt
& $PY update_firmware.py --yes                                        # 06d-refused.txt
& $PY update_firmware.py --list                                       # append to 06d
& $PY update_firmware.py --bootsel --yes                              # 06e-bootsel.txt
```

Expected:

- **6a**: `serial port gone after N s`, then `bootloader drive ['X:\\'] after N s`.
- **6b**: a `DRIVE X:\` line with `label='RPI-RP2'`. Its `type` matters: the
  updater looks only at type 2 (removable) and 3 (fixed). Also every other
  drive's "answered in" time, the network share's above all. In the PnP
  list the bootloader is `VID_2E8A&PID_0003`; one of its interfaces ("RP2
  Boot") may show without a driver, which is normal on Windows. Record what
  it shows.
- **6c**: 1 board running firmware, 1 `RPI-RP2` drive, the pyboard.
- **6d**: a refusal and a non-zero exit code, nothing written:
  `An RPI-RP2 drive is already present (X:\): a board is in its bootloader.`
  / `Finish that one first: python update_firmware.py --bootsel`; the
  `--list` after it identical to 6c.
- **6e**: `Writing the image to X:\`, `Back as <the missing serial> on COMn`,
  the read-back with both boards on `v1.0.2`, exit code 0.

## Step 7 - through git, if git is already installed

The researcher gets the folder by `git pull`, usually with
`core.autocrlf=true`. This reproduces that locally. Skip it, and say so, if
`git --version` fails; do not install git for it.

```powershell
$G = "$T\gitcheck"
New-Item -ItemType Directory -Force "$G\src\firmware\mouse-joystick" | Out-Null
Copy-Item "<share>\payload\v1\mouse-joystick\*" "$G\src\firmware\mouse-joystick\"
Copy-Item "<share>\reference\gitattributes.txt" "$G\src\.gitattributes"
git -C "$G\src" init
git -C "$G\src" -c core.autocrlf=true add -A
git -C "$G\src" -c core.autocrlf=true -c user.name=test -c user.email=test@example.invalid commit -m test
git -c core.autocrlf=true clone "$G\src" "$G\clone"
Set-Location "$G\clone\firmware\mouse-joystick"
Get-FileHash -Algorithm SHA256 *.uf2
& $PY update_firmware.py --list
& $PY update_firmware.py --verify
```

Save as `results/07-git-clone.txt`. Expected: the `.uf2` hash unchanged
(`dac3a7d3...83d7`), `checksum ok`, the same list and read-back as before.
Say which line endings `update_firmware.py` and `firmware.json` have in the
clone (LF expected for the `.py`, CRLF for the `.json`).

## Step 8 - Peter runs it by hand

The two questions the script asks, in a real console window, as the
researcher will see them. Ask Peter to open a Command Prompt (not through
you), and type, with the paths you used:

```bat
cd %USERPROFILE%\jfw-test\v1\mouse-joystick
%USERPROFILE%\jfw-test\venv\Scripts\python update_firmware.py
```

He answers `y` to both questions, then copies the whole window's text to
you or into `results/08-interactive.txt`. Save it verbatim and say that
Peter typed it. If he would rather not, say so in the report and run it
yourself with the answers piped in; that is weaker, so mark it as such.

## Step 9 - the end state

```powershell
Set-Location "$T\v1\mouse-joystick"
& $PY update_firmware.py --list
& $PY update_firmware.py --verify
```

Save as `results/09-end-state.txt`. Two boards running firmware, no
bootloader drive, both on `v1.0.2` with travel `-30.0 .. 0.0`.

## Step 10 - read the payload's README as the researcher

Read `payload/v1/mouse-joystick/README.md` as someone at a Windows PC who
has never seen this done. List what would have tripped you: a command that
does not work as written, output that differs from the sample, a Windows
behaviour it does not warn about, a recovery instruction you could not have
followed. Proposed wording is welcome.

## When a step fails

- A failure of the test setup (no Python, a port held by another program, a
  typo): fix the setup, note it, go on.
- A failure of the payload: stop there, keep the output, and work out why.
  Post the report with what you have. Do not go on to later steps that
  write to a board unless you are sure the failure does not affect them;
  when unsure, post and wait for my answer.
- Either way, do step 9 before you post, so the report says what state the
  boards are in.

## The report: `from-windows/001-report.md`

1. One line: PASS, PASS WITH FINDINGS, or FAIL.
2. A table: step, result (PASS / FAIL / SKIPPED), one line, results file.
3. The environment: Windows edition and build, Python version and source,
   pyserial version, the shell, how the hub is connected (direct, dock),
   the COM port of each board and of the pyboard, the drive letter the
   bootloader got, and the local start and end time of the session.
4. The timings from steps 5 and 6a.
5. What Peter saw on the screen during step 4, in his words.
6. Every difference from the expectations above and from the payload
   README's sample output, however small.
7. Proposed changes, as unified diffs against the `payload/v1` files, each
   with the observation that motivates it.
8. The state you left the boards in.
9. Anything you did that is not in this plan.
