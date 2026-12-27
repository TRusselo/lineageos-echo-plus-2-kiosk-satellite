#!/usr/bin/env python3
"""The release pipeline: donut's changes reach lidar's copy of its files, a
clash stops, and each release gets the next version."""
import importlib.util
import re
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
    """A release has the number of the upstream release in it, and -r1, -r2 for each build of it here."""

    def test_a_new_upstream_release_starts_at_r1(self):
        first = "# L\n\nIntro.\n\n## Unreleased\n\n### Added\n- x\n\n## 2026.12.2 - 2026-12-26\n\n- old\n"
        text, release = version.release(first, "2026-12-30", "donut-2026.12.9", True)
        self.assertEqual(release, "2026.12.9-r1")
        self.assertIn("## 2026.12.9-r1 - 2026-12-30\n", text)
        self.assertNotIn("Unreleased", text)
        self.assertIn("donut-2026.12.9", version.notes(text))
        self.assertIn("- x\n", version.notes(text))
        self.assertNotIn("- old", version.notes(text))

    def test_our_own_changes_count_up(self):
        text = "# L\n\n## 2026.12.5 - 2026-12-27\n\n- old\n"
        for want in ["2026.12.8-r1", "2026.12.8-r2"] + [f"2026.12.8-r{n}" for n in range(3, 12)]:
            text, release = version.release(text, "2027-01-02", "donut-2026.12.8", False)
            self.assertEqual(release, want)
            self.assertNotIn("upstream", version.notes(text))
        self.assertEqual(version.release(text, "2027-01-02", "donut-2026.12.80", True)[1], "2026.12.80-r1")

    def test_a_release_needs_an_upstream_number(self):
        with self.assertRaises(ValueError):
            version.release("# L\n", "2027-01-02", "", False)

    def test_the_build_takes_these_numbers_only(self):
        pattern = re.search(r'"\$release" =~ (\S+) \]\]', (CI / "build-release.sh").read_text())[1]
        self.assertTrue(re.search(pattern, "2026.12.8-r1") and re.search(pattern, "2026.12.8-r12"))
        for odd in ("2026.12.8", "2026.12.8-r1-dev", "2026.12.8-1", "2026.12.8-r"):
            self.assertFalse(re.search(pattern, odd), odd)



DONUT_LOG = """# Echo Dot (3rd gen) changelog

Intro.

## 2026.12.9 - 2026-12-28

### Added
- **Names resolve** ([#79](https://github.com/u/r/issues/79)). The Dot asks an Echo Dot. See [Network](docs/echo-dot-3rd-gen.md#network).
### Fixed
- **The camera of this chip** ([#101](https://github.com/u/r/issues/101)). MediaTek.

## 2026.12.8 - 2026-12-25

### Fixed
- **The Dot never sleeps.** A wake lock.

### Changed
- **The guide explains DNS.** Text.

## 2026.12.7 - 2026-12-23

### Fixed
- **Already in.** Text.
"""
BISCUIT_LOG = """# Echo Dot (2nd gen) changelog

## 2026.12.6 - 2026-12-28

### Added
- **Names now resolve** ([#79](https://github.com/u/r/issues/79)). Text.

## 2026.12.5 - 2026-12-25

### Fixed
- **The Dot never sleeps.** A wake lock.
- **Already in.** Text.

### Changed
- **The guide explains DNS.** Text.
"""


class UpstreamChanges(unittest.TestCase):
    """What upstream changed since the donut release that was in before. An entry is taken whole when the Echo Dot
    (2nd gen), which has another chip, has it too."""

    def changes(self, old="donut-2026.12.7", new="donut-2026.12.9"):
        return version.upstream_changes(DONUT_LOG, BISCUIT_LOG, old, new)

    def test_shared_changes_are_imported_from_every_release_in_between(self):
        text = self.changes()
        self.assertIn("- Added: **Names resolve** ", text)
        self.assertIn("- Fixed: **The Echo never sleeps.** A wake lock.\n", text)
        self.assertNotIn("Already in", text)

    def test_a_change_for_the_echo_is_only_named(self):
        text = self.changes()
        self.assertNotIn("MediaTek", text)
        self.assertIn("- Made for the Echo Dot (3rd gen), and carried over only where this Echo has the same parts: The camera of this chip.\n", text)

    def test_guide_changes_are_left_out(self):
        self.assertNotIn("DNS", self.changes())

    def test_the_text_fits_the_echo_and_its_links_work(self):
        text = self.changes()
        self.assertIn("The Echo asks an Echo Dot.", text)
        self.assertIn("](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/blob/main/docs/echo-dot-3rd-gen.md#network)", text)

    def test_only_up_to_the_release_that_is_merged(self):
        self.assertNotIn("Names resolve", self.changes(new="donut-2026.12.8"))

    def test_a_release_without_anything_shared_says_so(self):
        text = version.upstream_changes(DONUT_LOG, BISCUIT_LOG, "donut-2026.12.9", "donut-2026.12.9")
        self.assertEqual("- Nothing in it changes this Echo.\n", text)

    def test_the_release_carries_them(self):
        text, _ = version.release("# L\n\n## Unreleased\n\n### Fixed\n- ours\n", "2026-12-28", "donut-2026.12.9", True, self.changes())
        notes = version.notes(text)
        self.assertIn("### From upstream's [donut-2026.12.9](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/"
                      "releases/tag/donut-2026.12.9)\n- Added: ", notes)
        self.assertIn("- ours\n", notes)
        self.assertNotIn("Everything in upstream", notes)

    def test_the_pipeline_passes_the_release_that_was_in_before(self):
        script = (CI / "follow-upstream.sh").read_text()
        self.assertLess(script.index("--merged HEAD"), script.index("git merge -q"))
        self.assertIn('next-release.py release "$tag" "$previous"', script)


if __name__ == "__main__":
    unittest.main()
