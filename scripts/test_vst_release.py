import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import vst_release as release


class VstRelease(unittest.TestCase):
    def test_identity(self):
        for name in ("../LowEnd", "Low/End", "mix3-warm-channel"):
            with self.assertRaises(ValueError):
                release.identity(name, "1.0.0", False)
        for version in ("v1.0.0", "1.2", "1.2.3/abc", "01.2.3"):
            with self.assertRaises(ValueError):
                release.identity("LowEnd", version, False)
        self.assertNotEqual(release.identity("A B", "1.0.0", False), release.identity("A_B", "1.0.0", False))

    def test_only_manual_main(self):
        for event, ref in [("push", "refs/heads/main"), ("workflow_dispatch", "refs/heads/test")]:
            with patch.dict(os.environ, GITHUB_EVENT_NAME=event, GITHUB_REF=ref), self.assertRaises(ValueError):
                release.main(None)

    def test_installer_matches_windows_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "LowEnd.zip"
            binary = b"MZinstaller"
            digest = release.sha(binary)
            for payload in [binary, binary + b"changed"]:
                with zipfile.ZipFile(archive, "w") as z:
                    z.writestr("Setup-VST3.exe", payload)
                    z.writestr("setup.json", json.dumps(dict(plugin="LowEnd", version="1.1.0", sha256=digest)))
                if payload == binary:
                    installer, actual = release.verified_installer(archive, "LowEnd", "1.1.0")
                    self.assertEqual((installer.read_bytes(), actual), (binary, digest))
                    for args in [("Other", "1.1.0"), ("LowEnd", "2.0.0")]:
                        with self.assertRaises(ValueError):
                            release.verified_installer(archive, *args)
                else:
                    with self.assertRaises(ValueError):
                        release.verified_installer(archive, "LowEnd", "1.1.0")

    def test_verified_assets(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(release, "ROOT", Path(tmp)):
            archive = Path(tmp) / "test.zip"
            for warm in [False, True]:
                name = release.WARM if warm else "LowEnd"
                plugin = "Timox Mix3 Warm Channel" if warm else name
                binary = b"MZtest"
                with zipfile.ZipFile(archive, "w") as z:
                    p = dict(binarySha256=release.sha(binary))
                    z.writestr(f"{plugin}.vst3/Contents/x86_64-win/{plugin}.vst3", binary)
                    if warm:
                        z.writestr("sources/WarmChannel.dsp", "test")
                        p.update(builderRun="42", builderCommit="abc", tests="ctest Release: faust_render, vst3_host")
                    else:
                        data = json.dumps(dict(modelName=name, deliveryTarget="vst3")).encode()
                        model = Path(tmp) / "vst/LowEnd/model.json"
                        model.parent.mkdir(parents=True)
                        model.write_bytes(data)
                        z.writestr("model.json", data)
                        studio = f"{plugin}.vst3/Contents/x86_64-win/Studio/"
                        for file in ("StudioWindow.exe", "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll",
                                     "platforms/qwindows.dll"):
                            z.writestr(studio + file, b"MZpanel")
                        p["editorSha256"] = release.sha(b"MZpanel")
                        z.writestr("validator.txt", "Result: 47 tests passed, 0 tests failed\n100% tests passed")
                        p.update(builder="abc", modelSha256=release.sha(data), validator="passed")
                    z.writestr("provenance.json", json.dumps(p))
                digest = "sha256:" + release.sha(archive.read_bytes())
                self.assertEqual(release.verify(archive, digest, name, warm, "abc", "42")[0], plugin)
                if not warm:
                    bad = Path(tmp) / "incomplete.zip"
                    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(bad, "w") as target:
                        for path in source.namelist():
                            if not path.endswith("qwindows.dll"):
                                target.writestr(path, source.read(path))
                    with self.assertRaisesRegex(ValueError, "Éditeur Qt incomplet"):
                        release.verify(bad, "sha256:" + release.sha(bad.read_bytes()), name, warm, "abc", "42")
                for bad_hash, bad_commit in [("wrong", "abc"), (digest, "other")]:
                    with self.assertRaises(ValueError):
                        release.verify(archive, bad_hash, name, warm, bad_commit, "42")


if __name__ == "__main__":
    unittest.main()
