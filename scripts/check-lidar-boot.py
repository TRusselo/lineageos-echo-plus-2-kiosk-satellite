#!/usr/bin/env python3
"""Check the boot image in an Echo Plus (2nd gen) update zip.

usage: scripts/check-lidar-boot.py <ota zip> <packed kernel>

The load addresses are the stock boot image's. There is no second stage, so
its address does not matter. The kernel has to be the
packed one, byte for byte, and the image has to fit the partition.
"""
import struct
import sys
import zipfile

ADDRESSES = {"kernel": 0x40080000, "ramdisk": 0x44000000, "tags": 0x4E000000}
PARTITION = 16 * 1024 * 1024
# The kernel keeps its crash log here, and a ramdisk loaded over it stops the boot.
RESERVED = 0x44400000


def main() -> int:
    with zipfile.ZipFile(sys.argv[1]) as ota:
        boot = ota.read("boot.img")
    with open(sys.argv[2], "rb") as f:
        kernel = f.read()
    problems = []
    (size, kernel_at, ramdisk_size, ramdisk_at, second_size, _, tags_at, page,
     version, _) = struct.unpack_from("<10I", boot, 8)
    found = {"kernel": kernel_at, "ramdisk": ramdisk_at, "tags": tags_at}
    if boot[:8] != b"ANDROID!" or page != 2048 or version != 0 or second_size:
        problems.append("not a version 0 boot image with 2048 byte pages")
    problems += [f"{name} loads at {found[name]:#x}, not {want:#x}"
                 for name, want in ADDRESSES.items() if found[name] != want]
    if boot[page:page + size] != kernel:
        problems.append("the kernel is not the packed release")
    if ramdisk_at + ramdisk_size > RESERVED:
        problems.append("the ramdisk reaches into the kernel's reserved memory")
    if len(boot) > PARTITION:
        problems.append(f"{len(boot)} bytes do not fit the boot partition")
    if b"bootopt=64S3,32N2,64N2" not in boot[64:576]:
        problems.append("the command line does not ask for a 64-bit kernel")
    for problem in problems:
        print(f"boot.img: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
