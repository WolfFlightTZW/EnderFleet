import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from providers.docker_lab import DockerLab
from providers.qemu_lab import QemuLab

class LabTests(unittest.TestCase):
    def test_qemu_rejects_occupied_or_unknown_identity(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/"base"; base.write_bytes(b"fixture")
            root=Path(d)/"root"; root.mkdir()
            lab=QemuLab(root,base,"0"*128,32251,"test-guest")
            with patch.object(lab,"inventory",return_value={"other":"test-guest"}):
                with self.assertRaises(ValueError): lab.inspect()
            with patch.object(lab,"inspect",return_value={"state":"running","uuid":"a"}):
                with self.assertRaises(ValueError): lab.execute("standby",{"state":"running","uuid":"b"})

    def test_qemu_checksum_required(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/"base"; base.write_bytes(b"fixture")
            root=Path(d)/"root"; root.mkdir()
            lab=QemuLab(root,base,"0"*128,32251,"test-guest")
            with patch.object(lab,"inspect",return_value={"state":"absent"}):
                with self.assertRaisesRegex(ValueError,"checksum"): lab.deploy()
            self.assertFalse(lab.project.exists())

    def test_docker_rejects_unowned_name(self):
        with tempfile.TemporaryDirectory() as d:
            lab=DockerLab(d)
            with patch.object(lab,"call",return_value="a"*64+" ef-v02-disposable-web"):
                with self.assertRaises(ValueError): lab.inspect()

    def test_docker_reconcile_no_write(self):
        with tempfile.TemporaryDirectory() as d:
            lab=DockerLab(d)
            o={"state":"running","id":"a"*64,"image_id":"sha256:"+"b"*64}
            with patch.object(lab,"inspect",return_value=o), patch.object(lab,"call") as call:
                self.assertEqual(lab.execute("reconcile",o),o)
                call.assert_not_called()

if __name__=="__main__": unittest.main()
