import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmark_results import collect, project, read, sha, write, model_identity
from models import changed_models, select


class BenchmarkResultsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "models" / "New"
        self.folder.mkdir(parents=True)
        self.model = self.folder / "model.json"
        self.model.write_bytes(b'{"model":"new"}\n')
        self.bench = self.root / "bench"
        self.bench.mkdir()
        self.artifacts = self.root / "artifacts"
        self.output = self.artifacts / "faust-options-New-windows-x64" / "benchmark-profile" / "New"

    def report(self, blocked=False):
        r = {"modelSourceSha256": sha(self.model), "modelSha256": "normalized",
             "sourceCommit": "source", "benchmarkSources": {}, "status": "blocked" if blocked else "measured",
             "candidates": {}, "ranking": []}
        if not blocked:
            manifest = self.bench / "winner" / "compile-options.json"
            manifest.parent.mkdir()
            write(manifest, {"native": [{"argv": ["g++","-O3","-mfma","-I","headers"]}],
                             "generated": {}, "toolchain": {}})
            r["candidates"]["winner"] = {"faustOptions": ["-scal","-mcd","0"],
                "compileOptionsSha256": sha(manifest), "cases": {"full": [{"blockTimesNs": [1], "p99Ns": 1}]}}
            r["ranking"] = [{"candidate": "winner", "p99Ns": 1}]
        else:
            r["reason"] = "Source fichier"
        write(self.bench / "report.json", r)

    def test_project_and_collect(self):
        self.report()
        project(self.model, self.bench, self.output, "windows-x64-fma", "run")
        collect(self.root/"models", self.artifacts, ["New"])
        options=read(self.folder/"compile-options.json")["targets"]["windows-x64-fma"]
        self.assertEqual(options["cxxFlags"], ["-O3","-mfma"])
        self.assertEqual(options["faustOptions"], ["-scal","-mcd","0"])
        report=read(self.folder/"benchmark-report.json")["targets"]["windows-x64-fma"]
        self.assertNotIn("blockTimesNs", report["candidates"]["winner"]["cases"]["full"][0])

    def test_missing_does_not_discard_completed_results(self):
        self.report()
        project(self.model, self.bench, self.output, "windows-x64-fma", "run")
        with self.assertRaisesRegex(ValueError, "Missing"):
            collect(self.root/"models", self.artifacts, ["Missing", "New"])
        self.assertTrue((self.folder/"compile-options.json").is_file())

    def test_blocked_and_changed_model(self):
        self.report(blocked=True)
        project(self.model, self.bench, self.output, "windows-x64-fma", "run")
        self.assertIsNone(read(self.output/"compile-options.json")["targets"]["windows-x64-fma"])
        self.model.write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "autre modèle"):
            collect(self.root/"models", self.artifacts, ["New"])

    def test_cross_platform_model_identity(self):
        checkout=self.root/"windows.json"
        checkout.write_bytes(self.model.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(model_identity(checkout), model_identity(self.model))

    def test_changed_only(self):
        other=self.root/"models"/"Other"
        other.mkdir()
        (other/"model.json").write_text("{}")
        self.assertEqual(changed_models(["models/New/model.json","models/Other/compile-options.json"], self.root/"models"),
                         [{"mode":"folder","folder":"New"}])
        self.assertEqual(changed_models(["models/New/benchmark-report.json"], self.root/"models"), [])
        with self.assertRaisesRegex(ValueError,"sans autre mode"):
            select({"model_name":"New","benchmark_faust_options":True,"benchmark_audio":True}, self.root/"models")


if __name__ == "__main__":
    unittest.main()
