#!/usr/bin/env python3
"""Give CHANGELOG-lidar.md its next release, or print a release's notes.

usage: scripts/ci/next-release.py release <upstream tag or "">
       scripts/ci/next-release.py notes

Releases are numbered per month, as upstream's: 2026.12.1, 2026.12.2.
"""
import datetime
import re
import sys
from pathlib import Path

CHANGELOG = Path("CHANGELOG-lidar.md")


def release(text: str, date: str, upstream: str):
    year, month, _ = date.split("-")
    used = [int(n) for n in re.findall(rf"^## {year}\.{month}\.(\d+)\b", text, re.M)]
    number = f"{year}.{month}.{max(used, default=0) + 1}"
    heading = f"## {number} - {date}\n"
    if upstream:
        heading += (f"\n### Updated\n- Everything in upstream's [{upstream}](https://github.com/jxlarrea/"
                    f"lineageos-echo-kiosk-satellite/releases/tag/{upstream}) that applies to the Echo Plus.\n")
    if re.search(r"^## Unreleased\n", text, re.M):
        return re.sub(r"^## Unreleased\n", lambda _: heading, text, count=1, flags=re.M), number
    first = re.search(r"^## ", text, re.M)
    at = first.start() if first else len(text)
    return text[:at] + heading + "\n" + text[at:], number


def notes(text: str) -> str:
    """The newest release's part of the changelog, without its heading."""
    return re.split(r"^## .*\n", text, flags=re.M)[1].strip() + "\n"


def main() -> None:
    if sys.argv[1:] == ["notes"]:
        print(notes(CHANGELOG.read_text()), end="")
    elif len(sys.argv) == 3 and sys.argv[1] == "release":
        text, number = release(CHANGELOG.read_text(), datetime.date.today().isoformat(), sys.argv[2])
        CHANGELOG.write_text(text)
        print(number)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
