import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from models import adapt, select


class SelectionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def store(self, name):
        folder = self.root / name
        folder.mkdir()
        file = folder / 'model.json'
        file.write_text(json.dumps({'format': 'scmixer.mixer.v3', 'model': {'id': 'preset-1'}}))
        return file

    def test_draft_picks_only_folder(self):
        self.store("warm4")
        self.assertEqual(select({"draft": "true"}, self.root), [{"mode": "folder", "folder": "warm4"}])
        self.assertEqual(select({"draft": "false"}, self.root), [{"mode": "default"}])
        self.store("Console")
        with self.assertRaisesRegex(ValueError, "Console, warm4"):
            select({"draft": True}, self.root)
        self.assertEqual(select({"draft": True, "model_name": "warm4"}, self.root)[0]["folder"], "warm4")

    def test_draft_refuses_direct_and_batch(self):
        self.store("warm4")
        for extra in ({"model": "json"}, {"model_name": "all"}):
            with self.assertRaises(ValueError):
                select({"draft": True, **extra}, self.root)

    def test_experiment_isolated(self):
        self.store("warm4")
        trial = {"adaptive": "true", "model_name": "warm4"}
        self.assertEqual(select(trial, self.root), [{"mode": "folder", "folder": "warm4"}])
        for extra in ({"model": "json"}, {"model_name": "all"}, {"model_name": ""}, {"draft": "true"}):
            with self.assertRaises(ValueError):
                select({**trial, **extra}, self.root)

    def test_benchmark_faust_models(self):
        self.store("warm4")
        self.store("Console")
        trial = {"benchmark_faust_options": "true", "model_name": "warm4"}
        self.assertEqual(select(trial, self.root), [{"mode": "folder", "folder": "warm4"}])
        self.assertEqual([job["folder"] for job in select({**trial, "model_name": "all"}, self.root)],
                         ["Console", "warm4"])
        for extra in ({"model": "json"}, {"model_name": ""}, {"draft": "true"},
                      {"adaptive": True}, {"verify_audio": True}):
            with self.assertRaisesRegex(ValueError, "Benchmark Faust"):
                select({**trial, **extra}, self.root)

    def test_editor_wins(self):
        self.store('Mix4')
        for name in ('Mix4', 'all', ''):
            self.assertEqual(select({'model_name': name, 'model': 'scmixer.gz64:abc'}, self.root),
                             [{'mode': 'direct'}])

    def test_default_and_empty_library(self):
        self.assertEqual(select({}, self.root), [{'mode': 'default'}])
        with self.assertRaises(ValueError):
            select({'model_name': 'all'}, self.root)

    def test_one_or_all(self):
        file = self.store('Mix4')
        self.store('Console')
        self.assertEqual(select({'model_name': 'Mix4'}, self.root), [{'mode': 'folder', 'folder': 'Mix4'}])
        self.assertEqual([job['folder'] for job in select({'model_name': 'all'}, self.root)], ['Console', 'Mix4'])
        self.assertEqual(adapt('Mix4', self.root)['inputs'], {'model_name': 'Mix4', 'model': file.read_text()})

    def test_unknown_or_broken(self):
        file = self.store('Mix4')
        for name in ('mix4', '../Mix4', 'unknown'):
            with self.assertRaises(ValueError):
                select({'model_name': name}, self.root)
        file.write_text('{"version":"2.0.0"}')
        with self.assertRaises(ValueError):
            adapt('Mix4', self.root)
        file.unlink()
        with self.assertRaises(ValueError):
            select({'model_name': 'all'}, self.root)

    def test_collision(self):
        self.store('Mix 4')
        self.store('Mix-4')
        with self.assertRaises(ValueError):
            select({'model_name': 'all'}, self.root)


if __name__ == '__main__':
    unittest.main()
