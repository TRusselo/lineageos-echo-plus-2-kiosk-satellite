#!/usr/bin/env python3
"""The image tells Kiosk Satellite its own name and source, in the file its custom ROM guide describes."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYER = ROOT / "device/lidar"


class Manifest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((LAYER / "rom.json").read_text())

    def test_it_names_this_image_and_not_upstreams(self):
        rom = self.manifest["rom"]
        self.assertEqual(self.manifest["schemaVersion"], 1)
        self.assertEqual(rom["name"], "LineageOS for the Echo Plus (2nd gen)")
        self.assertEqual(rom["device"], "Echo Plus (2nd gen)")
        repository = "https://github.com/TRusselo/lineageos-echo-plus-2-kiosk-satellite"
        self.assertEqual(rom["repository"], repository)
        guide = rom["guideUrl"].removeprefix(repository + "/blob/main/")
        self.assertTrue((ROOT / guide).is_file(), guide)

    def test_the_version_is_the_one_the_updater_compares(self):
        self.assertEqual(self.manifest["rom"]["versionProperty"], "ro.biscuit.release")
        self.assertNotIn("version", self.manifest["rom"])
        self.assertIn("ro.biscuit.release=$(BISCUIT_RELEASE)", (ROOT / "common/config/dot.mk").read_text())

    def test_it_keeps_what_the_app_assumes_without_the_file(self):
        # Kiosk Satellite's own profile for these images is not used once there is a file.
        self.assertIs(self.manifest["hardware"]["fixedMicCapture"], True)
        self.assertIs(self.manifest["hardware"]["hasBattery"], False)

    def test_it_leaves_the_updater_to_the_property(self):
        self.assertNotIn("ota", self.manifest)

    def test_the_image_has_it_where_the_app_looks(self):
        makefile = re.sub(r"\\\n\s*", "", (LAYER / "device.mk").read_text())
        self.assertRegex(makefile, r"PRODUCT_COPY_FILES \+= .*lidar/rom\.json:"
                         r"\$\(TARGET_COPY_OUT_SYSTEM\)/etc/kiosk-satellite/rom\.json")


if __name__ == "__main__":
    unittest.main()
