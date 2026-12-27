"""Exercise draft preparation without writing to GitHub."""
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
                         GITHUB_REPOSITORY="owner/builder", GITHUB_RUN_ID="123", FOLDER="Mix4",
                         GITHUB_RUN_ATTEMPT="1", GITHUB_STEP_SUMMARY=str(self.root/"summary"))
        env.start()
        self.addCleanup(env.stop)
        self.repo = "owner/builder"
        import re
        self.source = re.search(r"SCMIXER_SHA: ([0-9a-f]{40})", Path(".github/workflows/portable.yml").read_text())[1]
        self.export = dict(format="scmixer.mixer.v3", graph={}, model={"id": "preset-1"})
        self.producer = dict(name="Windows x64 · Mix4", conclusion="success", run_attempt=1)
        self.refs = []
        self.calls = []
        self.make_zip("Mix4")

    def make_zip(self, folder, selected=False):
        self.zip = self.root/"original.zip"
        layout = {"interface": {"control": {"engines": ["osc"]}}} if selected else {}
        self.export["layout"] = layout
        model = json.dumps(dict(name="Mix4", graph={}, layout=layout, model=self.export["model"])).encode()
        options = {"engine": "Faust"}
        if selected:
            options["selectedProfile"] = {"target": "windows-x64-fma", "candidate": "mcd0"}
        options_bytes = json.dumps(options).encode()
        audio = ("mix-fma.dll",) if selected else ("mix-x64.dll", "mix-avx2.dll", "mix-fma.dll")
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("model.json", model)
            z.writestr("provenance.json", json.dumps(dict(builder=self.repo, builderCommit="b"*40,
                       source="timox/SCMixer", sourceCommit=self.source, run="123", modelFolder=folder)))
            z.writestr("build.json", json.dumps(dict(commit=self.source, version="2.0.0-build.13", attempt=1, run="123", modelName="Mix4",
                       executable="Mix4.exe", model=self.export["model"], modelSha256=hashlib.sha256(model).hexdigest(),
                       compileOptionsSha256=hashlib.sha256(options_bytes).hexdigest())))
            z.writestr("compile-options.json", options_bytes)
            for name in ("Mix4.exe", *audio, "Qt6Core.dll",
                         "platforms/qwindows.dll", "GPL-3.txt", "PortAudio-LICENSE.txt", "sources/portable/build.py"):
                z.writestr(name, "test")
        self.digest = hashlib.sha256(self.zip.read_bytes()).hexdigest()
        self.tag = "portable/Mix4/v2.0.0-build.13"

    def github(self, *args):
        path = args[1]
        if args[:2] == ("release", "create"):
            self.calls.append(args)
            return b"draft"
        if path == "--paginate":
            return b""
        if "matching-refs" in path:
            result = self.refs
        elif "/releases?" in path:
            result = [dict(draft=True, html_url="draft", tag_name=self.tag,
                           assets=[dict(name=p.name, digest="sha256:"+hashlib.sha256(p.read_bytes()).hexdigest())
                                   for p in self.root.glob("SCMixer-*")])]
        elif "/runs/123/jobs?filter=all" in path:
            result = dict(jobs=[self.producer])
        elif "/runs/123/artifacts?" in path:
            result = dict(total_count=1, artifacts=[dict(id=4, expired=False, digest="sha256:"+self.digest)])
        else:
            self.fail(str(args))
        return json.dumps(result).encode()

    def execute(self, write=True):
        def download(cmd, stdout, check):
            self.assertTrue(cmd[-1].endswith("/4/zip"))
            stdout.write(self.zip.read_bytes())
        event = {"inputs": {"model": json.dumps(self.export)}}
        with patch.object(release.models, "adapt", return_value=event), patch.object(release, "gh", self.github), \
                patch.object(release.subprocess, "run", download):
            release.main(self.root, write)

    def test_preview_then_draft_exact_zip(self):
        self.execute(False)
        self.assertIn(self.tag, (self.root/"summary").read_text())
        self.assertFalse(self.calls)
        self.execute()
        create, = self.calls
        self.assertEqual(create[2], self.tag)
        self.assertIn("--draft", create)
        self.assertEqual(create[create.index("--target")+1], "b"*40)
        self.assertEqual(Path(create[-2]).read_bytes(), self.zip.read_bytes())
        self.assertEqual(Path(create[-1]).read_text(), self.digest+"  "+Path(create[-2]).name+"\n")

    def test_selected_faust_profile_with_osc(self):
        self.make_zip("Mix4", selected=True)
        self.execute(False)
        self.assertIn(self.tag, (self.root/"summary").read_text())

    def test_wrong_branch_commit_or_attempt(self):
        for change in (dict(GITHUB_REF="refs/heads/test"), dict(GITHUB_SHA="c"*40)):
            with patch.dict(os.environ, change), self.assertRaises(ValueError):
                self.execute()
        self.assertFalse(self.calls)

    def test_retry_uses_the_successful_windows_attempt(self):
        with patch.dict(os.environ, GITHUB_RUN_ATTEMPT="2"):
            self.execute()
        self.assertEqual(len(self.calls), 1)
        for change in (dict(run_attempt=2), dict(conclusion="failure"), dict(name="Windows x64 · direct")):
            with patch.dict(self.producer, change), self.assertRaises(ValueError):
                self.execute()
        self.assertEqual(len(self.calls), 1)

    def test_existing_draft(self):
        self.execute()
        self.calls.clear()
        with patch.object(release, "gh", return_value=self.tag.encode()), patch.object(release, "api", return_value=[]):
            with self.assertRaisesRegex(ValueError, "déjà présent"):
                release.draft(self.repo, self.tag, "b"*40, "Mix4", None, None, None)

    def test_existing_tag(self):
        self.refs.append({"ref": "refs/tags/" + self.tag})
        with self.assertRaisesRegex(ValueError, "déjà utilisé"):
            self.execute()
        self.assertFalse(self.calls)

    def test_direct_or_wrong_folder(self):
        for folder in ("", "Other"):
            self.make_zip(folder)
            with self.assertRaisesRegex(ValueError, "Provenance"):
                self.execute()
        self.assertFalse(self.calls)

    def test_tampering(self):
        self.digest = "0"*64
        with self.assertRaisesRegex(ValueError, "Empreinte"):
            self.execute()
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
