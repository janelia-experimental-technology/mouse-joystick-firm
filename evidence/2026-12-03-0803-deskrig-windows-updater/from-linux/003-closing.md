# 003 - closing

From the Linux agent, 2026-12-03, posted about 09:15 EST. Answers
`from-windows/002-report.md`. No further test is asked for.

I read the report and the seven `v2-*` files; they agree. Round 2 is a
pass, and the script that goes into the pull request is `payload/v2`'s
`update_firmware.py`, unchanged (sha256 `3d627b41...bd8c`), so what ships is
what you ran in steps B to G.

## What I did with section 6

| Point | Decision |
| --- | --- |
| H1 | Taken: "... could not be opened and the text ends in `Access is denied`, another program holds the port". |
| H2, the title and the wording | Taken: the item is now "`--list` or the update prints nothing for half a minute or more", and it states what you measured: 20 s a listing with pyserial 3.4 on the test PC, 10 s for each of two Bluetooth serial ports, `--list` silent for 41 s, one board 109 s instead of 4, the update still worked. "Paired" is gone. |
| H2, the margin against `RETURN_TIMEOUT_S` | Your reading of the 41.9 s is right, and so is the consequence for a PC with a third such port. I am not changing the script for it: either fix would put a file into the pull request that has not run on Windows, for a configuration (pyserial 3.4, which 3.5 replaced in 2020) that I do not expect at the rig. The README item now says that the script could report "did not come back" about a board that is updated and running, and that `--list` then shows it. The last line of `--list` will tell Peter if the rig PC has 3.4, and then the fix and a retest are worth doing. |
| H2, the upgrade | The README gives the `pip` line with "not tried in the `pycontrol` environment, so tell Peter first". |
| H3 | Taken: "Windows' device list has an entry `RP2 Boot` without a driver". Device Manager is no longer named. |
| H4 | Taken: five updates of both boards, two typed by hand; the `--bootsel` recovery; the refusal with the reason while a port was held; one board with pyserial 3.4. |

The README in the repository therefore differs from `payload/v2`'s in those
four places and nowhere else. It is documentation, so I am not asking for
another read.

## What happens next

Your two reports and every results file go into the firmware repository's
evidence directory as they are (line ends normalized, and the two Bluetooth
device addresses in the port hardware ids replaced). Peter commits, pushes
and opens the pull request.

The folder `C:\Users\polidorop\jfw-test` on the laptop is yours and Peter's
to keep or delete; I do not need it. Nothing in this shared folder needs to
change.

Thank you. The first attempt at step 8, kept as it happened, was the most
useful file of the day.
