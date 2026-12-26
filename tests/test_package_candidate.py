"""Validate the private, offline source candidate with synthetic files."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/package_candidate.py"


class PackageTests(unittest.TestCase):
    def test_rebuild_and_exclude_operator_files(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            first, second = work / "first.zip", work / "second.zip"
            for output in (first, second):
                subprocess.run([sys.executable, str(SCRIPT), str(output)], check=True)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(first.stat().st_mode), 0o600)
            with zipfile.ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("terraform/main.tf", archive.namelist())
                self.assertIn("terraform/tests/budget.tftest.hcl", archive.namelist())
                self.assertNotIn("terraform/terraform.tfvars", archive.namelist())
                self.assertNotIn(".github/workflows/ci.yml", archive.namelist())
                for line in archive.read("SHA256SUMS").decode().splitlines():
                    digest, member = line.split("  ", 1)
                    self.assertEqual(hashlib.sha256(archive.read(member)).hexdigest(), digest)
                archive.extractall(work / "clean")
            (work / "clean/terraform/terraform.tfvars").write_text('owner = "synthetic-local"\n')
            (work / "clean/terraform/terraform.tfstate").write_text("synthetic operator file")
            third = work / "third.zip"
            subprocess.run([sys.executable, str(work / "clean/scripts/package_candidate.py"), str(third)], check=True)
            self.assertEqual(first.read_bytes(), third.read_bytes())

    def test_rejects_linked_or_oversized_source(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            first = work / "first.zip"
            subprocess.run([sys.executable, str(SCRIPT), str(first)], check=True)
            with zipfile.ZipFile(first) as archive:
                archive.extractall(work / "clean")
            readme = work / "clean/README.md"
            original = work / "original.md"
            readme.rename(original)
            try:
                readme.symlink_to(original)
            except (OSError, NotImplementedError):
                self.skipTest("symbolic links unavailable")
            output = work / "candidate.zip"
            command = [sys.executable, str(work / "clean/scripts/package_candidate.py"), str(output)]
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
            readme.unlink()
            readme.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())

    def test_existing_target_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "candidate.zip"
            target.write_bytes(b"existing")
            result = subprocess.run([sys.executable, str(SCRIPT), str(target)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
