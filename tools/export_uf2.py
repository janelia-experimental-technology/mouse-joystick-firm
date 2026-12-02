"""Stage a built firmware image for a rig PC to flash without a toolchain.

Copies `.pio/build/<example>/<env>/firmware.uf2` to a destination folder as
`mouse-joystick-firm-<version>-<env>.uf2` and writes `firmware.json` beside it
(version, SHA-256, the travel limits the image enforces, the source commit).
The destination is the rig repository's `firmware/mouse-joystick/`, whose
`update_firmware.py` checks the image against that manifest before it writes
a board and compares each board's `ID` and `LIMITS` replies with it after.

The version is `git describe --tags --always --dirty`, the string the build
compiled in as `ID`'s `fw` (tools/git_version.py). The tool refuses an image
whose embedded version is not the tree's current one (a stale build), and
refuses a version that is not a clean tag unless `--allow-dirty` is given: a
rig runs tagged firmware, and `fw=` is how a session's log names it.

Standard library only.

Usage:
    pixi run build examples/PyControlLinkQp mouse_joystick_qp_rev2
    python tools/export_uf2.py --dest <joystick-rig checkout>/firmware/mouse-joystick
    python tools/export_uf2.py --dest /tmp/try --allow-dirty      (a bench build)
"""

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def travel_limits():
    text = (ROOT / "src" / "Conversions.hpp").read_text()
    lo = re.search(r"constexpr float kTravelLoDeg = (-?[\d.]+)f;", text)
    hi = re.search(r"constexpr float kTravelHiDeg = (-?[\d.]+)f;", text)
    if not lo or not hi:
        sys.exit("kTravelLoDeg/kTravelHiDeg not found in src/Conversions.hpp")
    return float(lo.group(1)), float(hi.group(1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", required=True, help="folder to write the image and firmware.json into")
    ap.add_argument("--example", default="examples/PyControlLinkQp")
    ap.add_argument("--env", default="mouse_joystick_qp_rev2")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="accept a version that is not a clean tag (bench builds only)")
    args = ap.parse_args()

    build = ROOT / ".pio" / "build" / args.example / args.env
    uf2, binary = build / "firmware.uf2", build / "firmware.bin"
    if not uf2.exists() or not binary.exists():
        sys.exit("No build at %s. Run: pixi run build %s %s" % (build, args.example, args.env))

    version = git("describe", "--tags", "--always", "--dirty")
    if version.encode() + b"\0" not in binary.read_bytes():
        sys.exit("The image at %s was not built from this tree (%s is not in it). Rebuild first."
                 % (build, version))
    clean_tag = re.fullmatch(r"v\d+\.\d+\.\d+", version) is not None
    if not clean_tag and not args.allow_dirty:
        sys.exit("%s is not a clean tag. Commit, tag, rebuild, then export; or pass --allow-dirty "
                 "for a bench build." % version)

    dest = pathlib.Path(args.dest).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("mouse-joystick-firm-*.uf2"):
        old.unlink()
    name = "mouse-joystick-firm-%s-%s.uf2" % (version, args.env)
    shutil.copyfile(uf2, dest / name)
    lo, hi = travel_limits()
    manifest = {
        "file": name,
        "version": version,
        "sha256": hashlib.sha256((dest / name).read_bytes()).hexdigest(),
        "travel_lo": lo,
        "travel_hi": hi,
        "source": "mouse-joystick-firm %s, %s, env %s" % (git("rev-parse", "HEAD"), args.example, args.env),
        "released": clean_tag,
        "exported": datetime.date.today().isoformat(),
    }
    (dest / "firmware.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("%s -> %s" % (uf2.relative_to(ROOT), dest / name))
    print(json.dumps(manifest, indent=2))
    if not clean_tag:
        print("NOT A RELEASE: %s. Do not commit this image to the rig repository." % version)


if __name__ == "__main__":
    main()
