import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from grains import parse_grains, query

class GrainTests(unittest.TestCase):
    def test_parse_only_safe_fields(self):
        self.assertEqual(parse_grains('warning\n{"node":{"os":"Debian","private":"hidden"}}', "node"),
                         {"os": "Debian"})

    def test_wrong_target_rejected(self):
        with self.assertRaises(ValueError):
            parse_grains('{"other":{"os":"Debian"}}', "node")

    def test_exact_discovered_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"master").write_text("roster_file: "+str(p/"roster"))
            (p/"roster").write_text("node: {host: example.invalid}")
            calls=[]
            def runner(argv, **kwargs):
                calls.append(argv)
                return SimpleNamespace(returncode=0,stdout='{"node":{"os":"Debian"}}')
            self.assertEqual(query(d,"node","salt-ssh",runner),{"os":"Debian"})
            self.assertIn("-L",calls[0])
            with self.assertRaises(ValueError):
                query(d,"*","salt-ssh",runner)
            with self.assertRaises(ValueError):
                query(d,"other","salt-ssh",runner)
