#!/usr/bin/env python3
"""The order the display's updater puts release numbers in, with its own Java code."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "common/dot/biscuit-service/src/com/amazon/biscuit/service/SystemUpdate.java"


def jdk():
    """The folder with javac: this computer's or the source tree's."""
    found = shutil.which("javac")
    tree = Path(os.environ.get("LINEAGE_TREE", ROOT / "lineage-18.1")) / "prebuilts/jdk/jdk11/linux-x86/bin"
    return Path(found).parent if found else tree if (tree / "javac").is_file() else None


@unittest.skipUnless(jdk(), "no javac here")
class Order(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.dir.cleanup)
        source = SOURCE.read_text()
        methods = [re.search(rf"^    static {name}\(.*?^    }}\n", source, re.M | re.S)[0]
                   for name in (r"int\[\] parseVersion", "int compare")]
        (Path(cls.dir.name) / "Order.java").write_text("class Order {\n" + "".join(methods) + """
    public static void main(String[] a) {
        for (int i = 0; i < a.length; i += 2) {
            int[] x = parseVersion(a[i]), y = parseVersion(a[i + 1]);
            System.out.println(x == null || y == null ? "none" : "" + compare(x, y));
        }
    }
}
""")
        subprocess.run([jdk() / "javac", "-d", cls.dir.name, Path(cls.dir.name) / "Order.java"], check=True)

    def order(self, *pairs):
        out = subprocess.run([jdk() / "java", "-cp", self.dir.name, "Order", *(v for p in pairs for v in p)],
                             check=True, capture_output=True, text=True).stdout.split()
        return dict(zip(pairs, out))

    def test_newer(self):
        newer = [("2026.12.8-r1", "2026.12.5"), ("2026.12.8-r2", "2026.12.8-r1"), ("2026.12.8-r10", "2026.12.8-r9"),
                 ("2026.12.9-r1", "2026.12.8-r12"), ("2027.01.1-r1", "2026.12.8-r3"), ("2026.12.8-r1", "2026.12.8"),
                 ("2026.12.8-r2", "2026.12.8-r1-dev")]
        self.assertEqual(self.order(*newer), {p: "1" for p in newer})
        older = [(b, a) for a, b in newer]
        self.assertEqual(self.order(*older), {p: "-1" for p in older})

    def test_a_dev_build_counts_as_the_release_it_follows(self):
        same = [("2026.12.8-r1-dev", "2026.12.8-r1"), ("2026.12.5-dev", "2026.12.5"), ("2026.12.8-r3", "2026.12.8-r3")]
        self.assertEqual(self.order(*same), {p: "0" for p in same})

    def test_odd_numbers_are_not_a_release(self):
        odd = [("2026.12", "2026.12.5"), ("2026.12.8.1", "2026.12.5"), ("x", "2026.12.5"), ("", "2026.12.5")]
        self.assertEqual(self.order(*odd), {p: "none" for p in odd})


if __name__ == "__main__":
    unittest.main()
