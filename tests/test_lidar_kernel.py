#!/usr/bin/env python3
"""The Echo Plus (2nd gen)'s kernel: Image.gz with the stock boot image's
lidar device trees behind MediaTek's KERNEL header."""
import gzip
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts/pack-lidar-kernel.py"
spec = importlib.util.spec_from_file_location("pack_lidar_kernel", SCRIPT)
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


def dtb(name: bytes, pad: int = 0) -> bytes:
    body = name + b"\0" + bytes(pad)
    return b"\xd0\x0d\xfe\xed" + struct.pack(">I", len(body) + 8) + body


def boot_image(dtbs, wrapper_name=b"KERNEL"):
    body = gzip.compress(b"stock kernel") + b"".join(dtbs)
    wrapper = struct.pack("<II", 0x58881688, len(body)) + wrapper_name.ljust(32, b"\0")
    kernel = wrapper.ljust(512, b"\xff") + body
    header = b"ANDROID!" + struct.pack("<10I", len(kernel), 0x40080000, 0, 0x44000000, 0,
                                       0x40F00000, 0x4E000000, 2048, 0, 0)
    return header.ljust(2048, b"\0") + kernel


LIDAR = [dtb(b"amzn,lidar-a"), dtb(b"amzn,lidar-b", 40)]
IMAGE = gzip.compress(b"our kernel")


class PackKernel(unittest.TestCase):
    def test_layout(self):
        kernel = pack.pack(boot_image([LIDAR[0], dtb(b"amzn,other"), LIDAR[1]]), IMAGE)
        self.assertEqual(kernel[8:14], b"KERNEL")
        self.assertEqual(struct.unpack_from("<I", kernel, 4)[0], len(kernel) - 512)
        self.assertEqual(kernel[512:], IMAGE + LIDAR[0] + LIDAR[1])

    def test_rejects_a_boot_image_without_lidar(self):
        with self.assertRaises(ValueError):
            pack.pack(boot_image([dtb(b"amzn,other")]), IMAGE)

    def test_rejects_other_input(self):
        with self.assertRaises(ValueError):
            pack.pack(b"not a boot image".ljust(4096, b"\0"), IMAGE)
        with self.assertRaises(ValueError):
            pack.pack(boot_image(LIDAR, b"ROOTFS"), IMAGE)
        with self.assertRaises(ValueError):
            pack.pack(boot_image(LIDAR), b"Image, not gzip")


if __name__ == "__main__":
    unittest.main()
