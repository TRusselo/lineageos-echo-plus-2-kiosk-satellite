#!/usr/bin/env python3
"""Carry donut's changes between two upstream releases over to lidar.

usage: scripts/ci/port-donut.py <old upstream commit> <new upstream commit>

lidar's files started as a copy of donut's, so a merge alone leaves lidar
without donut's later fixes. Each changed donut file is merged three ways
into lidar's. A clash is listed, leaves lidar's file as it was and makes the
script fail, for a person to sort out.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TREES = ("sources/device/amazon/donut", "device/donut", "patches/donut")


def rename(data: bytes) -> bytes:
    """donut's text as lidar's copy has it. The kernel source that gives
    lidar its headers is still donut's."""
    data = re.sub(rb"donut(?!_defconfig)", b"lidar", data)
    data = data.replace(b"Donut", b"Lidar").replace(b"Echo Dot (3rd gen)", b"Echo Plus (2nd gen)")
    return data.replace(b"Echo Dot 3rd Gen (KS)", b"Echo Plus 2nd Gen (KS)")


def port(root: Path, old: str, new: str) -> list:
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True).stdout

    def show(commit, path):
        found = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{path}"], capture_output=True)
        return rename(found.stdout) if found.returncode == 0 else None

    clashes = []
    changed = git("diff", "--name-only", "--no-renames", "-z", old, new, "--", *TREES)
    for path in filter(None, changed.decode().split("\0")):
        target_path = path.replace("donut", "lidar")
        target = root / target_path
        base, theirs = show(old, path), show(new, path)
        ours = target.read_bytes() if target.is_file() else None
        if base == theirs or ours == theirs:
            continue
        if ours == base:
            if theirs is None:
                target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(theirs)
                mode = git("ls-tree", new, "--", path).split()[0]
                target.chmod(0o755 if mode == b"100755" else 0o644)
            continue
        if None in (base, theirs, ours):
            clashes.append(target_path)
            continue
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / name for name in ("ours", "base", "theirs")]
            for file, data in zip(files, (ours, base, theirs)):
                file.write_bytes(data)
            merged = subprocess.run(["git", "merge-file", "-p", *map(str, files)], capture_output=True)
        if merged.returncode != 0:
            clashes.append(target_path)
        else:
            target.write_bytes(merged.stdout)
    return clashes


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    clashes = port(Path.cwd(), sys.argv[1], sys.argv[2])
    for path in clashes:
        print(f"CLASH {path}: donut's change does not fit lidar's version")
    return 1 if clashes else 0


if __name__ == "__main__":
    sys.exit(main())
