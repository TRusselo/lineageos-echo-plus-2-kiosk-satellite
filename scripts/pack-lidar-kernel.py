#!/usr/bin/env python3
"""Make the Echo Plus (2nd gen)'s kernel for its boot image.

usage: scripts/pack-lidar-kernel.py <stock boot image> <Image.gz> <output>

The bootloader picks the board revision's device tree from the ones behind
Image.gz. Amazon has not released lidar's, so they come from the stock boot
image, with MediaTek's 512-byte KERNEL header in front, as in that image.
"""
import struct
import sys
import zlib
from pathlib import Path

HEADER = 512
MKIMG_MAGIC = 0x58881688
DTB_MAGIC = b"\xd0\x0d\xfe\xed"
COMPATIBLE = b"amzn,lidar"


def read_stock(image: bytes):
    """The KERNEL header and the lidar device trees of a stock boot image."""
    if image[:8] != b"ANDROID!":
        raise ValueError("not an Android boot image")
    kernel_size = struct.unpack_from("<I", image, 8)[0]
    page = struct.unpack_from("<I", image, 36)[0]
    kernel = image[page:page + kernel_size]
    if len(kernel) < HEADER or struct.unpack_from("<I", kernel)[0] != MKIMG_MAGIC \
            or kernel[8:14] != b"KERNEL":
        raise ValueError("the kernel has no MediaTek KERNEL header")
    body = kernel[HEADER:HEADER + struct.unpack_from("<I", kernel, 4)[0]]
    unzip = zlib.decompressobj(16 + zlib.MAX_WBITS)
    unzip.decompress(body)
    tail, offset, dtbs = unzip.unused_data, 0, []
    while (start := tail.find(DTB_MAGIC, offset)) >= 0:
        size = struct.unpack_from(">I", tail, start + 4)[0]
        if size < 8 or start + size > len(tail):
            raise ValueError("a device tree in the boot image is cut short")
        if COMPATIBLE in tail[start:start + size]:
            dtbs.append(tail[start:start + size])
        offset = start + size
    if not dtbs:
        raise ValueError("no lidar device tree in the boot image")
    return kernel[:HEADER], dtbs


def pack(stock: bytes, image_gz: bytes) -> bytes:
    if image_gz[:2] != b"\x1f\x8b":
        raise ValueError("the kernel is not an Image.gz")
    wrapper, dtbs = read_stock(stock)
    body = image_gz + b"".join(dtbs)
    header = bytearray(wrapper)
    struct.pack_into("<I", header, 4, len(body))
    return bytes(header) + body


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    stock, image_gz, output = map(Path, sys.argv[1:])
    output.write_bytes(pack(stock.read_bytes(), image_gz.read_bytes()))


if __name__ == "__main__":
    main()
