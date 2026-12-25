"""Exercise both dispatch modes without writing to GitHub."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import release


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, GITHUB_REF="refs/heads/main", GITHUB_SHA="b"*40,
                         GITHUB_REPOSITORY="owner/builder", BUILD_ID="123", FOLDER="Mix4",
                         VERSION="1.0.0", CONFIRMATION="", GITHUB_STEP_SUMMARY=str(self.root/"summary"))
        env.start()
        self.addCleanup(env.stop)
        self.repo = "owner/builder"
        self.run = dict(id=123, run_attempt=1, repository=dict(full_name=self.repo),
                        head_repository=dict(full_name=self.repo), head_sha="b"*40, head_branch="main",
                        event="workflow_dispatch", path=".github/workflows/portable.yml",
                        status="completed", conclusion="success")
        self.export = dict(format="scmixer.mixer.v3", graph={}, model={"id": "preset-1"})
        self.refs = []
        self.calls = []
        self.make_zip("Mix4")

    def make_zip(self, folder):
        self.zip = self.root/"original.zip"
        model = json.dumps(dict(name="Mix4", graph={}, layout={}, model=self.export["model"])).encode()
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("model.json", model)
            z.writestr("provenance.json", json.dumps(dict(builder=self.repo, builderCommit="b"*40,
                       source="timox/SCMixer", sourceCommit="a"*40, run="123", modelFolder=folder)))
            z.writestr("build.json", json.dumps(dict(commit="a"*40, attempt=1, run="123", modelName="Mix4",
                       executable="Mix4.exe", model=self.export["model"], modelSha256=hashlib.sha256(model).hexdigest())))
            for name in ("Mix4.exe", "mix-x64.dll", "mix-avx2.dll", "mix-fma.dll", "Qt6Core.dll",
                         "platforms/qwindows.dll", "GPL-3.txt", "PortAudio-LICENSE.txt", "sources/portable/build.py"):
                z.writestr(name, "test")
        self.digest = hashlib.sha256(self.zip.read_bytes()).hexdigest()
        self.confirm = f"{self.repo} private portable/Mix4/v1.0.0 {self.digest}"

    def github(self, *args):
        path = args[1]
        if args[:2] == ("release", "create"):
            self.calls.append(args)
            return b"https://github.com/owner/builder/releases/test"
        if "/contents/models/" in path:
            return json.dumps(self.export).encode()
        if "/contents/.github/" in path:
            return b"  SCMIXER_SHA: " + b"a"*40
        if "matching-refs" in path:
            result = self.refs
        elif path.endswith("/git/refs"):
            self.calls.append(args)
            result = {}
        elif "/releases/tags/" in path:
            result = dict(draft=False, assets=[dict(name=p.name, digest="sha256:"+hashlib.sha256(p.read_bytes()).hexdigest())
                                               for p in self.root.glob("SCMixer-*")])
        elif "/artifacts?" in path:
            result = dict(total_count=1, artifacts=[dict(id=4, expired=False, digest="sha256:"+self.digest)])
        elif "/runs/" in path:
            result = self.run
        else:
            result = {"visibility": "private"}
        return json.dumps(result).encode()

    def execute(self, confirmation="", publish=False):
        def download(cmd, stdout, check):
            self.assertTrue(cmd[-1].endswith("/4/zip"))
            stdout.write(self.zip.read_bytes())
        with patch.dict(os.environ, CONFIRMATION=confirmation), patch.object(release, "gh", self.github), \
                patch.object(release.subprocess, "run", download):
            release.main(self.root, publish)

    def test_preview_then_publish_exact_zip(self):
        self.execute()
        self.assertIn(self.confirm, (self.root/"summary").read_text())
        self.assertFalse(self.calls)
        self.execute(self.confirm, True)
        tag, create = self.calls
        self.assertIn("ref=refs/tags/portable/Mix4/v1.0.0", tag)
        self.assertIn("sha="+"b"*40, tag)
        self.assertIn("--verify-tag", create)
        self.assertEqual(Path(create[-2]).read_bytes(), self.zip.read_bytes())
        self.assertEqual(Path(create[-1]).read_text(), self.digest+"  "+Path(create[-2]).name+"\n")

    def test_invalid_confirmation(self):
        for value in ("", "yes", self.confirm.replace("private", "public")):
            with self.assertRaises(ValueError):
                self.execute(value, True)
        self.assertFalse(self.calls)

    def test_wrong_branch_commit_or_failed_run(self):
        for change in (dict(head_branch="test"), dict(head_sha="c"*40), dict(conclusion="failure"),
                       dict(path="other.yml"), dict(run_attempt=2)):
            with patch.dict(self.run, change), self.assertRaises(ValueError):
                self.execute(self.confirm, True)
        self.assertFalse(self.calls)

    def test_existing_tag(self):
        self.refs.append({"ref": "refs/tags/portable/Mix4/v1.0.0"})
        with self.assertRaisesRegex(ValueError, "déjà utilisé"):
            self.execute(self.confirm, True)
        self.assertFalse(self.calls)

    def test_direct_or_wrong_folder(self):
        for folder in ("", "Other"):
            self.make_zip(folder)
            with self.assertRaisesRegex(ValueError, "Provenance"):
                self.execute(self.confirm, True)
        self.assertFalse(self.calls)

    def test_tampering(self):
        self.digest = "0"*64
        with self.assertRaisesRegex(ValueError, "Empreinte"):
            self.execute(self.confirm, True)
        self.assertFalse(self.calls)

    def test_bad_inputs(self):
        for key, value in (("FOLDER", "all"), ("FOLDER", "../test"), ("VERSION", "1.0"), ("BUILD_ID", "abc")):
            with patch.dict(os.environ, {key: value}), self.assertRaises(ValueError):
                self.execute(self.confirm, True)
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
