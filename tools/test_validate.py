"""Tests for the zip checks in validate.py, without the network: each release's download is a zip built here.

    python3 -m unittest discover tools
"""
import hashlib
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import validate  # noqa: E402

PLUGIN_ID = "5a0b1e2c-3d4f-4a5b-8c6d-7e8f90a1b2c3"


def zip_of(manifest, files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def check(manifest, files, contracts):
    """The errors check_download reports for a release of this zip listed under these contracts."""
    data = zip_of({"id": PLUGIN_ID, "name": "Pub Pack", "version": "1.0.0", **manifest}, files)
    release = {"version": "1.0.0", "contractsVersion": contracts, "apiVersion": 9,
               "url": "https://example.test/pack.zip", "sha256": hashlib.sha256(data).hexdigest(), "sizeBytes": len(data)}
    validate.errors.clear()
    validate.warnings.clear()
    original = validate.fetch
    validate.fetch = lambda url: data
    try:
        validate.check_download({"id": PLUGIN_ID, "name": "Pub Pack"}, release)
    finally:
        validate.fetch = original
    return list(validate.errors)


class SoundPacks(unittest.TestCase):
    SOUNDS = {"sounds": [{"name": "Bell", "file": "sounds/bell.mp3"}, {"file": "clink.ogg"}]}
    FILES = {"sounds/bell.mp3": b"ID3", "clink.ogg": b"OggS"}

    def test_a_sound_only_plugin_listed_for_the_contracts_that_introduced_sounds_passes(self):
        self.assertEqual([], check(self.SOUNDS, self.FILES, "1.4.0"))

    def test_a_sound_pack_listed_for_older_contracts_is_an_error(self):
        errors = check(self.SOUNDS, self.FILES, "1.2.0")
        self.assertTrue(any("needs contracts 1.4.0" in e for e in errors), errors)

    def test_a_sound_missing_from_the_zip_is_an_error(self):
        errors = check(self.SOUNDS, {"sounds/bell.mp3": b"ID3"}, "1.4.0")
        self.assertTrue(any("clink.ogg" in e for e in errors), errors)

    def test_a_sound_that_is_not_audio_is_an_error(self):
        errors = check({"sounds": [{"file": "notes.txt"}]}, {"notes.txt": b"x"}, "1.4.0")
        self.assertTrue(any("notes.txt" in e for e in errors), errors)

    def test_themes_and_sounds_together_need_the_sound_contracts(self):
        manifest = {**self.SOUNDS, "themes": [{"file": "neon.css"}]}
        self.assertEqual([], check(manifest, {**self.FILES, "neon.css": b":root{}"}, "1.4.0"))


class ThemePacks(unittest.TestCase):
    def test_a_theme_only_plugin_still_needs_only_the_contracts_that_introduced_themes(self):
        self.assertEqual([], check({"themes": [{"file": "neon.css"}]}, {"neon.css": b":root{}"}, "1.2.0"))

    def test_a_theme_only_plugin_listed_for_the_sound_contracts_is_an_error(self):
        errors = check({"themes": [{"file": "neon.css"}]}, {"neon.css": b":root{}"}, "1.4.0")
        self.assertTrue(any("needs contracts 1.2.0" in e for e in errors), errors)


class NothingToLoad(unittest.TestCase):
    def test_no_code_and_no_content_is_still_an_error(self):
        errors = check({}, {}, "1.2.0")
        self.assertTrue(any("entryAssembly" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
