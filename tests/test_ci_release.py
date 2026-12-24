#!/usr/bin/env python3
"""The release pipeline: donut's changes reach lidar's copy of its files, a
clash stops, and each release gets the next version."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

CI = Path(__file__).resolve().parent.parent / "scripts/ci"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), CI / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


port = load("port-donut")
version = load("next-release")

DONUT = "sources/device/amazon/donut"
LIDAR = "sources/device/amazon/lidar"
LINES = [f"line {i}\n" for i in range(20)]


class PortDonut(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.git("init", "-q")
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES))
        self.write(f"{DONUT}/gone.sh", "x\n")
        self.write(f"{LIDAR}/a.mk", "name lidar\n" + "".join(LINES[:18]) + "ours\n" + LINES[19])
        self.write(f"{LIDAR}/gone.sh", "x\n")
        self.old = self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def test_carries_changes_over_and_keeps_ours(self):
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES).replace("line 3\n", "donut fix\n"))
        self.write(f"{DONUT}/donut-new.sh", "echo donut\n")
        (self.root / DONUT / "gone.sh").unlink()
        self.assertEqual(port.port(self.root, self.old, self.commit()), [])
        merged = (self.root / LIDAR / "a.mk").read_text()
        self.assertIn("lidar fix\n", merged)
        self.assertIn("ours\n", merged)
        self.assertEqual((self.root / LIDAR / "lidar-new.sh").read_text(), "echo lidar\n")
        self.assertFalse((self.root / LIDAR / "gone.sh").exists())

    def test_reports_a_clash_and_leaves_the_file(self):
        before = (self.root / LIDAR / "a.mk").read_text()
        self.write(f"{DONUT}/a.mk", "name donut\n" + "".join(LINES).replace("line 18\n", "theirs\n"))
        self.assertEqual(port.port(self.root, self.old, self.commit()), [f"{LIDAR}/a.mk"])
        self.assertEqual((self.root / LIDAR / "a.mk").read_text(), before)

    def test_reports_a_removed_file_lidar_changed(self):
        self.write(f"{LIDAR}/gone.sh", "ours\n")
        self.commit()
        (self.root / DONUT / "gone.sh").unlink()
        self.assertEqual(port.port(self.root, self.old, self.commit()), [f"{LIDAR}/gone.sh"])

    def test_keeps_the_kernel_headers_config(self):
        self.assertEqual(port.rename(b"lineage_donut_defconfig lineage_donut"),
                         b"lineage_donut_defconfig lineage_lidar")


class NextRelease(unittest.TestCase):
    def test_versions(self):
        first = "# L\n\nIntro.\n\n## Unreleased\n\n### Added\n- x\n"
        text, release = version.release(first, "2026-12-23", "donut-2026.12.4")
        self.assertEqual(release, "2026.12.1")
        self.assertIn("## 2026.12.1 - 2026-12-23\n", text)
        self.assertNotIn("Unreleased", text)
        self.assertIn("- x\n", text)
        text, release = version.release(text, "2026-12-30", "donut-2026.12.5")
        self.assertEqual(release, "2026.12.2")
        self.assertLess(text.index("2026.12.2"), text.index("2026.12.1"))
        self.assertIn("donut-2026.12.5", version.notes(text))
        self.assertNotIn("- x", version.notes(text))
        self.assertEqual(version.release(text, "2027-01-02", "")[1], "2027.01.1")


if __name__ == "__main__":
    unittest.main()
