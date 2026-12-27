#!/usr/bin/env python3
"""Give CHANGELOG-lidar.md its next release, or print a release's notes.

usage: scripts/ci/next-release.py release <upstream tag or ""> [<upstream tag that was in before>]
       scripts/ci/next-release.py notes

Releases are numbered per month, as upstream's: 2026.12.1, 2026.12.2.

Upstream's changes come from its changelog of the Echo Dot (3rd gen), donut.
"""
import datetime
import re
import sys
from pathlib import Path

CHANGELOG = Path("CHANGELOG-lidar.md")
UPSTREAM = "https://github.com/jxlarrea/lineageos-echo-kiosk-satellite"


def entries(text: str):
    """(release, section, entry) for every entry of an upstream changelog."""
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        for section in re.split(r"^### ", part, flags=re.M)[1:]:
            for entry in re.findall(r"^- (.*(?:\n(?!- |#).+)*)", section, re.M):
                yield part.split()[0], section.split("\n")[0].strip(), entry


def title(entry: str) -> str:
    bold = re.match(r"\*\*(.+?)\*\*", entry)
    return (bold[1] if bold else entry.split(". ")[0]).strip(" .")


def issues(entry: str) -> set:
    return set(re.findall(r"/(?:issues|pull)/\d+", entry))


def upstream_changes(donut: str, biscuit: str, old: str, new: str) -> str:
    """What donut's releases after old, up to new, changed. The Echo Dot (2nd gen), biscuit, has another chip, so
    what both have is not about one Echo's hardware and is in this image too. The rest is only named: port-donut.py
    carries it over, but not what a person left out, such as the Dot's microphones."""
    def number(tag):
        return tuple(int(n) for n in re.findall(r"\d+", tag))
    shared = [(title(e).lower(), issues(e)) for _, _, e in entries(biscuit)]
    taken, left = [], []
    for release_, section, entry in entries(donut):
        if not number(old) < number(release_) <= number(new) or re.search(r"\bguides?\b", title(entry)):
            continue
        if any(title(entry).lower() == name or issues(entry) & numbers for name, numbers in shared):
            text = re.sub(r"(?<!Echo )\bDot\b", "Echo", entry)
            text = re.sub(r"\]\((?!https?:|#)", f"]({UPSTREAM}/blob/main/", text)
            taken.append(f"- {section}: {text}\n")
        else:
            left.append(title(entry))
    if left:
        taken.append(f"- Made for the Echo Dot (3rd gen), and carried over only where this Echo has the same parts: "
                     f"{'; '.join(left)}.\n")
    return "".join(taken) or "- Nothing in it changes this Echo.\n"


def release(text: str, date: str, upstream: str, changes: str = ""):
    year, month, _ = date.split("-")
    used = [int(n) for n in re.findall(rf"^## {year}\.{month}\.(\d+)\b", text, re.M)]
    number = f"{year}.{month}.{max(used, default=0) + 1}"
    heading = f"## {number} - {date}\n"
    if upstream:
        heading += (f"\n### From upstream's [{upstream}]({UPSTREAM}/releases/tag/{upstream})\n"
                    + (changes or "- Everything in it that applies to the Echo Plus (2nd gen).\n"))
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
    elif len(sys.argv) in (3, 4) and sys.argv[1] == "release":
        tag, old = (sys.argv[2:] + [""])[:2]
        changes = ""
        if tag and old:
            donut, biscuit = (Path(f"CHANGELOG-{name}.md") for name in ("donut", "biscuit"))
            if donut.exists() and biscuit.exists():
                changes = upstream_changes(donut.read_text(), biscuit.read_text(), old, tag)
        text, number = release(CHANGELOG.read_text(), datetime.date.today().isoformat(), tag, changes)
        CHANGELOG.write_text(text)
        print(number)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
