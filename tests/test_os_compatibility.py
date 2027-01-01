import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from os_compatibility import lookup, controller_version, preferred_paths

ROOT=Path(__file__).resolve().parents[1]

class CompatibilityTests(unittest.TestCase):
    def test_preference_uses_only_approved_paths_and_exact_evidence(self):
        row=lookup(ROOT/"os-compatibility.json",os="AlmaLinux",release="9.9",
                   arch="x86_64",provider="qemu",salt="3008.7")
        paths=["/usr/bin/python3","/usr/bin/python3.11"]
        self.assertEqual(preferred_paths(paths,row),paths[::-1])
        self.assertEqual(preferred_paths(paths[:1],row),paths[:1])
        self.assertEqual(preferred_paths(paths,None),paths)
        self.assertEqual(preferred_paths(paths,dict(row,thin=False)),paths)

    def test_exact_evidence_and_unknown(self):
        args=dict(os="AlmaLinux",release="9.9",arch="x86_64",provider="qemu",salt="3008.7")
        row=lookup(ROOT/"os-compatibility.json",**args)
        self.assertTrue(row["thin"])
        self.assertEqual(row["python"],"3.11")
        self.assertIsNone(row["minion"])
        for key,value in (("release","other"),("provider","virtualbox"),("salt","unknown")):
            self.assertIsNone(lookup(ROOT/"os-compatibility.json",**dict(args,**{key:value})))

    def test_alpine_scoped_convergence(self):
        row=lookup(ROOT/"os-compatibility.json",os="Alpine",release="3.25.1",
                   arch="x86_64",provider="qemu",salt="3008.7")
        self.assertTrue(row["ssh"])
        self.assertTrue(row["thin_ping"])
        self.assertTrue(row["thin"])
        self.assertIn("zero-change",row["state"])
        self.assertIsNone(row["minion"])

    def test_duplicate_evidence_rejected(self):
        args=dict(os="Example",release="1",arch="x86_64",provider="qemu",salt="1")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"matrix.json"
            path.write_text(json.dumps(dict(schema=1,entries=[args,args])))
            with self.assertRaises(ValueError):lookup(path,**args)

    def test_unique_keys_and_explicit_transport_status(self):
        rows=json.loads((ROOT/"os-compatibility.json").read_text())["entries"]
        fields=("os","release","arch","provider","salt")
        self.assertEqual(len(rows),len({tuple(r[k] for k in fields) for r in rows}))
        for row in rows:
            for key in ("ssh","raw","thin_ping","thin","relenv","minion"):
                self.assertIn(row[key],(True,False,None))

if __name__=="__main__":unittest.main()
