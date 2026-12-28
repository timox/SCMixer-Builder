import base64
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from stage import stage


class StageTest(unittest.TestCase):
    def test_roundtrip(self):
        data = {'deliveryTarget': 'vst3', 'modelName': 'LowEnd'}
        payload = 'scmixer.gz64:' + base64.b64encode(gzip.compress(json.dumps(data).encode())).decode()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / 'vst').mkdir()
            with patch('generate.ROOT', root), patch('stage.ROOT', root):
                stage('LowEnd', payload)
                stage('LowEnd', '')
                for name in ('../LowEnd', 'A/B', 'nul', 'lowend', 'Other', 'foo.bar', 'A '):
                    with self.assertRaises(ValueError):
                        stage(name, payload)
                self.assertEqual(json.loads((root / 'vst/LowEnd/model.json').read_bytes()), data)
                self.assertFalse((root / 'models').exists())


if __name__ == '__main__':
    unittest.main()
