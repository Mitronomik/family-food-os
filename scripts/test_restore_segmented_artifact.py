"""Synthetic adversarial tests: no restricted source data required."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.restore_segmented_artifact import restore


def digest(data):
    return hashlib.sha256(data).hexdigest()


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payload = [b"abc", b"defg", b"hi"]
        full = b"".join(self.payload)
        self.sha = digest(full)
        self.output = self.root / "archive.zip"
        self.manifest = self.root / "manifest.json"
        self.data = {
            "original": {
                "name": self.output.name, "bytes": len(full), "sha256": self.sha
            },
            "parts": [],
        }
        for index, chunk in enumerate(self.payload, 1):
            name = f"archive.zip.part{index:02d}"
            self.data["parts"].append(
                {"name": name, "bytes": len(chunk), "sha256": digest(chunk)}
            )
            (self.root / name).write_bytes(chunk)
        self.write_manifest()

    def write_manifest(self):
        raw = json.dumps(self.data).encode()
        self.manifest.write_bytes(raw)
        self.manifest_sha = digest(raw)

    def run_restore(self):
        return restore(
            self.manifest, self.root, self.output, self.manifest_sha, self.sha
        )

    def assert_rejected(self):
        with self.assertRaises((ValueError, OSError)):
            self.run_restore()
        self.assertFalse(self.output.exists())

    def test_exact_restore_with_binary_suffix(self):
        (self.root / "archive.zip.part02").rename(self.root / "archive.zip.part02.bin")
        self.assertEqual(self.run_restore()["sha256"], self.sha)
        self.assertEqual(self.output.read_bytes(), b"".join(self.payload))

    def test_bad_manifest_pin(self):
        self.manifest_sha = "0" * 64
        self.assert_rejected()

    def test_bad_archive_pin(self):
        self.sha = "0" * 64
        self.assert_rejected()

    def test_missing_part(self):
        (self.root / "archive.zip.part02").unlink()
        self.assert_rejected()

    def test_ambiguous_suffix(self):
        (self.root / "archive.zip.part02.bin").write_bytes(self.payload[1])
        self.assert_rejected()

    def test_tampered_part(self):
        (self.root / "archive.zip.part02").write_bytes(b"xxxx")
        self.assert_rejected()

    def test_oversize_part(self):
        (self.root / "archive.zip.part02").write_bytes(b"defg!")
        self.assert_rejected()

    def test_short_part(self):
        (self.root / "archive.zip.part02").write_bytes(b"def")
        self.assert_rejected()

    def test_reordered_parts(self):
        self.data["parts"].reverse()
        self.write_manifest()
        self.assert_rejected()

    def test_duplicate_part(self):
        self.data["parts"][1] = self.data["parts"][0]
        self.write_manifest()
        self.assert_rejected()

    def test_path_escape(self):
        self.data["parts"][0]["name"] = "../archive.zip.part01"
        self.write_manifest()
        self.assert_rejected()

    def test_existing_output_preserved(self):
        self.output.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            self.run_restore()
        self.assertEqual(self.output.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
