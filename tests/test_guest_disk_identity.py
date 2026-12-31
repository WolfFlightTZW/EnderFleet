import tempfile
import unittest
from pathlib import Path
from guest_disk_identity import identity,verify

class IdentityTests(unittest.TestCase):
    def test_renumber_and_replacement(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/'disk';p.write_bytes(b'synthetic')
            mount=dict(target='/home',fstype='btrfs',uuid='filesystem-one',fsroot='/@home',device=54)
            args=('466195d4-8c6d-4430-8f78-31b731d9af45',['qemu','-drive',str(p)])
            original=identity(p,*args,lambda _:mount)
            mount['device']=53
            self.assertTrue(verify(original,identity(p,*args,lambda _:mount)))
            mount['uuid']='filesystem-two'
            with self.assertRaises(ValueError):verify(original,identity(p,*args,lambda _:mount))
            mount['uuid']='filesystem-one'
            p.rename(p.with_name('old'));p.write_bytes(b'synthetic')
            with self.assertRaises(ValueError):verify(original,identity(p,*args,lambda _:mount))
            with self.assertRaises(ValueError):verify(original,dict(original,vm_uuid='changed'))

if __name__=='__main__':unittest.main()
