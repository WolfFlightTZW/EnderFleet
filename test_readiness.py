import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from readiness import inspect

class ReadinessTests(unittest.TestCase):
    @patch("readiness.shutil.which", return_value=None)
    def test_missing_config(self, _):
        with tempfile.TemporaryDirectory() as d:
            r = inspect(d)
            self.assertFalse(r["transport_available"])
            self.assertEqual(r["selected_directory"]["master"], "unavailable")

    @patch("readiness.shutil.which", side_effect=lambda x: "/fixture/salt-ssh" if x == "salt-ssh" else None)
    def test_standalone_ssh(self, _):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"master").write_text("fixture")
            r = inspect(d)
            self.assertTrue(r["transport_available"])
            self.assertFalse(r["tools"]["salt-master"])
            self.assertTrue(any("Standalone" in s for s in r["recommendations"]))
