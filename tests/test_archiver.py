"""Unit tests for PackIt archiver logic."""

import unittest
import tempfile
import shutil
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from archiver import Archiver


class TestArchiver(unittest.TestCase):
    def setUp(self):
        self.src = tempfile.mkdtemp()
        self.dst = tempfile.mkdtemp()
        for name in ["a.txt", "b.txt", "sub/c.txt"]:
            path = os.path.join(self.src, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(name)

    def tearDown(self):
        shutil.rmtree(self.src, ignore_errors=True)
        shutil.rmtree(self.dst, ignore_errors=True)

    def test_scan(self):
        a = Archiver(self.src, self.dst, granularity="none", hash_algo="none")
        a.scan()
        self.assertEqual(len(a.files), 3)

    def test_group_none(self):
        a = Archiver(self.src, self.dst, granularity="none", hash_algo="none", threshold_files=0)
        a.scan()
        a.assign_groups()
        self.assertEqual(len(a.zip_groups), 1)

    def test_dry_run(self):
        a = Archiver(self.src, self.dst, granularity="none", hash_algo="none", dry_run=True)
        a.run()
        zpath = os.path.join(self.dst, "packit_all.zip")
        self.assertFalse(os.path.exists(zpath))

    def test_exclude(self):
        a = Archiver(self.src, self.dst, granularity="none", hash_algo="none", excludes=["*.txt"])
        a.scan()
        self.assertEqual(len(a.files), 0)


if __name__ == "__main__":
    unittest.main()
